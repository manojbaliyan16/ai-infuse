"""One battle from start to vote. The model calls and the random choice are passed in, so tests need neither network nor luck."""
import random
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from arena_clone.battle import store
from arena_clone.battle.clean import clean_answer
from arena_clone.config import KEY_HELP, LABELS, MAX_PROMPT_CHARS, PAIR
from arena_clone.battle.groq_client import ask as groq_ask
from arena_clone.battle.groq_client import list_models as groq_list_models
from arena_clone.battle.leak import names_itself
from arena_clone.models import AppError, Battle, Standing
from arena_clone.battle.scoring import standings, verdict


@dataclass
class Started:
    battle_id: str
    answer_a: str
    answer_b: str
    leak_notice: bool  # an answer names its maker, so the blind is weaker for this battle
    truncated: bool  # an answer was cut at the length cap
    battles_left: int | None  # the lower of the two models' daily requests left


@dataclass
class Reveal:
    battle_id: str
    choice: str
    model_a: str
    model_b: str
    label_a: str
    label_b: str
    standings: dict[str, Standing]
    verdict: str


def _void(db, prompt, model_a, model_b) -> None:
    store.create_battle(db, Battle(str(uuid.uuid4()), prompt, model_a, model_b, "", "", status="void"))


def start_battle(prompt: str, api_key: str, db, *, ask=groq_ask, list_models=groq_list_models, rng=None) -> Started:
    rng = rng or random.Random()
    prompt = (prompt or "").strip()
    if not prompt:
        raise AppError("Type a prompt first.")
    if len(prompt) > MAX_PROMPT_CHARS:
        raise AppError(f"The prompt is longer than {MAX_PROMPT_CHARS} characters. Shorten it.")
    if not api_key or not api_key.strip():
        raise AppError(KEY_HELP)
    store.init(db)

    available = list_models(api_key)
    missing = [LABELS[m] for m in PAIR if m not in available]
    if missing:
        raise AppError(f"{' and '.join(missing)} is not available for this key, so the battle cannot start.")

    # Which model is shown as A is chosen here, at random, and saved with the battle.
    model_a, model_b = (PAIR[1], PAIR[0]) if rng.random() < 0.5 else (PAIR[0], PAIR[1])

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(ask, model, prompt, api_key) for model in (model_a, model_b)]
        outcomes = []
        for future in futures:
            try:
                outcomes.append(future.result())
            except AppError as e:
                outcomes.append(e)
    failed = next((o for o in outcomes if isinstance(o, AppError)), None)
    if failed is not None:
        _void(db, prompt, model_a, model_b)
        raise failed

    text_a, text_b = (clean_answer(o.text) for o in outcomes)
    for model, text in ((model_a, text_a), (model_b, text_b)):
        if not text:
            _void(db, prompt, model_a, model_b)
            raise AppError(f"{LABELS[model]} returned an empty answer")

    battle_id = str(uuid.uuid4())
    store.create_battle(db, Battle(battle_id, prompt, model_a, model_b, text_a, text_b))
    left = [o.requests_left for o in outcomes if o.requests_left is not None]
    return Started(
        battle_id=battle_id,
        answer_a=text_a,
        answer_b=text_b,
        leak_notice=names_itself(text_a) or names_itself(text_b),
        truncated=any(o.truncated for o in outcomes),
        battles_left=min(left) if left else None,
    )


def cast_vote(battle_id: str, choice: str, db) -> Reveal:
    store.init(db)
    store.record_vote(db, battle_id, choice)
    battle = store.get_battle(db, battle_id)
    table = standings(store.all_votes(db), PAIR)
    return Reveal(
        battle_id=battle_id,
        choice=choice,
        model_a=battle.model_a,
        model_b=battle.model_b,
        label_a=LABELS[battle.model_a],
        label_b=LABELS[battle.model_b],
        standings=table,
        verdict=verdict(table, LABELS),
    )
