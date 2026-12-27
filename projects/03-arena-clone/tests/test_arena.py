import threading

import pytest

from arena_clone.battle import store
from arena_clone.battle.arena import cast_vote, start_battle
from arena_clone.config import LABELS, MAX_PROMPT_CHARS, PAIR
from arena_clone.models import Answer, AppError

KEY = "gsk_test_key"


class Coin:
    """Stands in for random.Random: below 0.5 swaps the models, 0.5 and above keeps PAIR order."""

    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


def fake_ask(texts=None, left=None, truncated=(), fail=None):
    texts = texts or {PAIR[0]: "answer from the first model", PAIR[1]: "answer from the second model"}
    left = left or {}
    calls = []

    def ask(model, prompt, api_key):
        calls.append((model, prompt, api_key))
        if fail and model in fail:
            raise AppError(fail[model])
        return Answer(text=texts[model], truncated=model in truncated, requests_left=left.get(model))

    ask.calls = calls
    return ask


def all_models(key):
    return list(PAIR) + ["whisper-large-v3"]


@pytest.fixture
def db(tmp_path):
    return tmp_path / "arena.db"


def battle(db, ask=None, coin=0.9, prompt="Explain hash maps", models=all_models):
    return start_battle(prompt, KEY, db, ask=ask or fake_ask(), list_models=models, rng=Coin(coin))


def test_a_battle_returns_both_answers_and_saves_it_as_pending(db):
    started = battle(db)
    saved = store.get_battle(db, started.battle_id)
    assert (started.answer_a, started.answer_b) == ("answer from the first model", "answer from the second model")
    assert saved.status == "pending" and saved.prompt == "Explain hash maps"
    assert (saved.answer_a, saved.answer_b) == (started.answer_a, started.answer_b)


def test_the_position_is_random_and_what_is_saved_matches_what_was_shown(db):
    kept = battle(db, coin=0.9)
    swapped = battle(db, coin=0.1)
    kept_row, swapped_row = store.get_battle(db, kept.battle_id), store.get_battle(db, swapped.battle_id)
    assert (kept_row.model_a, kept_row.model_b) == (PAIR[0], PAIR[1])
    assert (swapped_row.model_a, swapped_row.model_b) == (PAIR[1], PAIR[0])
    # the text shown as A in the swapped battle is the second model's answer
    assert swapped.answer_a == "answer from the second model" and swapped_row.answer_a == swapped.answer_a


def test_both_models_get_the_same_prompt_and_key_once_each(db):
    ask = fake_ask()
    battle(db, ask=ask)
    assert sorted(ask.calls) == sorted([(PAIR[0], "Explain hash maps", KEY), (PAIR[1], "Explain hash maps", KEY)])


def test_the_two_models_are_asked_at_the_same_time(db):
    barrier = threading.Barrier(2, timeout=5)

    def ask(model, prompt, api_key):
        barrier.wait()  # raises BrokenBarrierError if the second call never starts while the first waits
        return Answer(text=f"answer from {model}")

    start_battle("q", KEY, db, ask=ask, list_models=all_models, rng=Coin(0.9))


def test_reasoning_text_is_removed_from_both_answers(db):
    ask = fake_ask({PAIR[0]: "<think>plan</think>Clean one", PAIR[1]: "Clean two"})
    started = battle(db, ask=ask)
    assert (started.answer_a, started.answer_b) == ("Clean one", "Clean two")


@pytest.mark.parametrize("prompt, fragment", [("   ", "Type a prompt"), ("x" * (MAX_PROMPT_CHARS + 1), "longer than")])
def test_a_bad_prompt_is_refused_before_any_model_is_called(db, prompt, fragment):
    ask = fake_ask()
    with pytest.raises(AppError, match=fragment):
        battle(db, ask=ask, prompt=prompt)
    assert ask.calls == []


def test_no_key_explains_how_to_make_one(db):
    with pytest.raises(AppError, match="console.groq.com"):
        start_battle("q", "  ", db, ask=fake_ask(), list_models=all_models, rng=Coin(0.9))


def test_a_pair_model_missing_from_the_key_is_named_and_nothing_is_asked(db):
    ask = fake_ask()
    with pytest.raises(AppError, match="not available for this key") as info:
        battle(db, ask=ask, models=lambda key: [PAIR[0]])
    assert LABELS[PAIR[1]] in str(info.value) and ask.calls == []


def test_a_failing_model_voids_the_battle_and_nothing_can_be_voted(db):
    ask = fake_ask(fail={PAIR[1]: "Qwen 3.8 27B (Alibaba Cloud) hit Groq's rate limit."})
    with pytest.raises(AppError, match="rate limit"):
        battle(db, ask=ask)
    assert store.all_votes(db) == []


def test_an_answer_that_is_empty_after_cleaning_voids_the_battle(db):
    ask = fake_ask({PAIR[0]: "<think>only thoughts</think>", PAIR[1]: "fine"})
    with pytest.raises(AppError, match="empty answer"):
        battle(db, ask=ask)


def test_an_answer_naming_its_maker_sets_the_leak_notice(db):
    assert battle(db, ask=fake_ask({PAIR[0]: "I am a model from OpenAI.", PAIR[1]: "ok"})).leak_notice is True
    assert battle(db).leak_notice is False


def test_battles_left_is_the_lower_of_the_two_daily_limits(db):
    assert battle(db, ask=fake_ask(left={PAIR[0]: 66, PAIR[1]: 99})).battles_left == 66
    assert battle(db, ask=fake_ask(left={PAIR[1]: 12})).battles_left == 12
    assert battle(db).battles_left is None


def test_a_cut_answer_sets_the_truncated_flag(db):
    assert battle(db, ask=fake_ask(truncated=(PAIR[1],))).truncated is True
    assert battle(db).truncated is False


def test_a_vote_for_a_is_credited_to_whichever_model_was_shown_as_a(db):
    kept = battle(db, coin=0.9)
    reveal = cast_vote(kept.battle_id, "a", db)
    assert (reveal.model_a, reveal.label_a, reveal.label_b) == (PAIR[0], LABELS[PAIR[0]], LABELS[PAIR[1]])
    assert reveal.standings[PAIR[0]].wins == 1 and reveal.standings[PAIR[1]].losses == 1

    swapped = battle(db, coin=0.1)
    reveal = cast_vote(swapped.battle_id, "a", db)  # A was the second model this time
    assert reveal.model_a == PAIR[1]
    assert reveal.standings[PAIR[1]].wins == 1 and reveal.standings[PAIR[0]].wins == 1  # one win each across the two battles


def test_the_reveal_carries_the_verdict(db):
    reveal = cast_vote(battle(db).battle_id, "tie", db)
    assert reveal.verdict.startswith("Too few votes")


def test_voting_twice_or_on_an_unknown_battle_is_refused(db):
    started = battle(db)
    cast_vote(started.battle_id, "b", db)
    with pytest.raises(AppError, match="already voted"):
        cast_vote(started.battle_id, "a", db)
    with pytest.raises(AppError, match="not found"):
        cast_vote("nope", "a", db)
    assert len(store.all_votes(db)) == 1
