import pytest

from arena_clone.battle import store
from arena_clone.config import LABELS, PAIR
from arena_clone.screen.handlers import make_handlers
from arena_clone.models import Answer

ENV_KEY = "gsk_env_key_111"
BOX_KEY = "gsk_box_key_222"


class Coin:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


def fake_ask(error=None):
    calls = []

    def ask(model, prompt, api_key):
        calls.append((model, api_key))
        if error is not None:
            raise error
        return Answer(text=f"answer number {PAIR.index(model) + 1}", requests_left=50)

    ask.calls = calls
    return ask


@pytest.fixture
def make(tmp_path):
    def _make(ask=None, env=None, models=None):
        env = {"GROQ_API_KEY": ENV_KEY} if env is None else env
        return make_handlers(tmp_path / "arena.db", ask or fake_ask(), models or (lambda key: list(PAIR)), Coin(0.9), env)

    return _make


def run(battle, prompt="Explain hash maps", key=""):
    return list(battle(prompt, key))


def test_a_battle_shows_progress_first_and_then_the_answers_and_the_vote_buttons(make):
    battle, _ = make()
    out = run(battle)
    assert len(out) == 2
    assert "In progress" in out[0][0] and out[0][2]["visible"] is False
    status, answers, votes, battle_id, reveal = out[1]
    assert "Answer A" in answers and "Answer B" in answers
    assert votes["visible"] is True and battle_id and reveal == ""


def test_the_key_comes_from_the_environment_unless_the_box_has_one(make):
    ask = fake_ask()
    battle, _ = make(ask=ask)
    run(battle)
    run(battle, key=f"  {BOX_KEY}  ")
    assert {key for _, key in ask.calls[:2]} == {ENV_KEY} and {key for _, key in ask.calls[2:]} == {BOX_KEY}


def test_no_key_anywhere_explains_how_to_make_one_and_asks_no_model(make):
    ask = fake_ask()
    battle, _ = make(ask=ask, env={})
    out = run(battle)
    assert 'role="alert"' in out[-1][0] and "console.groq.com" in out[-1][0] and ask.calls == []


def test_an_empty_prompt_is_explained(make):
    battle, _ = make()
    assert "Type a prompt first." in run(battle, prompt="  ")[-1][0]


def test_a_known_error_is_shown_as_an_alert_and_the_vote_buttons_stay_hidden(make):
    from arena_clone.models import AppError

    battle, _ = make(ask=fake_ask(error=AppError("Qwen hit Groq's rate limit")))
    status, answers, votes, battle_id, reveal = run(battle)[-1]
    assert 'role="alert"' in status and "rate limit" in status
    assert answers == "" and votes["visible"] is False and battle_id == ""


def test_an_unexpected_crash_shows_a_generic_message_and_logs_only_the_type(make, caplog):
    battle, _ = make(ask=fake_ask(error=ValueError(f"boom {ENV_KEY}")))
    with caplog.at_level("ERROR", logger="ai_arena_clone"):
        out = run(battle)
    assert "Something went wrong" in out[-1][0] and ENV_KEY not in out[-1][0] and "boom" not in out[-1][0]
    assert "ValueError" in caplog.text and ENV_KEY not in caplog.text and "boom" not in caplog.text
    assert caplog.records and all(r.name == "ai_arena_clone" for r in caplog.records)


def test_nothing_shown_before_the_vote_names_a_model_or_contains_the_key(make):
    battle, _ = make()
    shown = " ".join(str(part) for step in run(battle) for part in step)
    for model in PAIR:
        assert model not in shown and LABELS[model] not in shown
    assert "gpt-oss" not in shown and "Qwen" not in shown
    assert ENV_KEY not in shown


def test_voting_returns_the_reveal_and_the_scoreboard_and_hides_the_buttons(make, tmp_path):
    battle, vote = make()
    battle_id = run(battle)[-1][3]
    status, votes, reveal = vote("a", battle_id)
    assert status == "" and votes["visible"] is False
    assert f"Answer A was <strong>{LABELS[PAIR[0]]}</strong>" in reveal and "Score so far" in reveal
    assert len(store.all_votes(tmp_path / "arena.db")) == 1


def test_a_second_vote_and_a_vote_with_no_battle_are_explained_and_not_counted(make, tmp_path):
    battle, vote = make()
    battle_id = run(battle)[-1][3]
    vote("a", battle_id)
    assert "already voted" in vote("b", battle_id)[0]
    assert "Start a battle first." in vote("a", "")[0]
    assert len(store.all_votes(tmp_path / "arena.db")) == 1
