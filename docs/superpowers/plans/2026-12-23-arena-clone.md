# AI Arena Clone Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A local web page where one prompt goes to two real Groq models, the answers are shown side by side with the names hidden, the user votes, and then the names and a head-to-head score are revealed.

**Architecture:** Plain Python modules with the model calls and the random choice passed in, so every rule is tested without the network. SQLite keeps the battles and votes, and a battle is voted on once, inside one transaction. The Gradio page is a thin layer over `handlers.py`, and the server, not the browser, decides which model a vote is for.

**Tech Stack:** Python 3.12, Gradio 6.34, the `openai` SDK pointed at Groq, SQLite (`sqlite3`), pytest. Dev tools only: Pillow and `websockets` (headless Chrome driver).

## Global Constraints

- Spec: `docs/superpowers/specs/2026-12-23-arena-clone-design.md`. This plan follows it.
- The pair is fixed: `openai/gpt-oss-120b` and `qwen/qwen3.8-27b`, both through Groq. Fake models exist only inside automated tests. The app and the final check use the real models.
- No model name may reach the browser before the vote. The A and B order is random per battle and is saved with the battle.
- The Groq key comes from `GROQ_API_KEY` in `.env` or the key box. It is never saved, logged, shown or committed. Provider errors become fixed messages.
- Each model gets the same prompt, the same system prompt and the same 700 token cap. Reasoning text is switched off with each model's own setting and stripped if it appears.
- Tests are written first and must be seen failing for the stated reason. Tests never call Groq.
- Do not commit, and do not push, until the owner says so. Stage explicit paths only, never `git add -A`. No `Co-Authored-By` or other Claude line in commit messages.
- Never use em-dashes in code, text or messages. No emoji.
- Python path from the project folder: `../../.venv/bin/python`. Run every command from `projects/03-arena-clone`.

## What a real check showed before this plan was written (2026-12-23)

- The key can list 11 models. Only three are chat models: `openai/gpt-oss-120b`, `openai/gpt-oss-20b` and `qwen/qwen3.8-27b`. The rest are speech, safety or Arabic-only models.
- With `include_reasoning=false` and `reasoning_effort=low` (gpt-oss) or `reasoning_effort=none` (Qwen), neither model returned reasoning text or `<think>` tags. Short answers used 49 and 69 tokens.
- Groq's rate limits are per model, and the response headers `x-ratelimit-remaining-requests` give the daily requests left for that model. Plain `create()` drops headers, so the client uses `with_raw_response`.
- Both models name their maker if asked ("OpenAI", "Alibaba"). The blind therefore leaks unless it is guarded, which is why there is a shared system prompt and a warning when an answer names its maker.

---

### Task 1: Settings, shared types, answer cleaning and the leak check

Everything the other modules agree on, plus two small pure functions.

**Files:**
- Create: `pytest.ini`, `config.py`, `models.py`, `clean.py`, `leak.py`
- Test: `tests/test_config.py`, `tests/test_clean.py`, `tests/test_leak.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `PAIR`, `LABELS`, `PARAMS`, `MAX_TOKENS`, `MAX_PROMPT_CHARS`, `MIN_DECISIVE_VOTES`, `SYSTEM_PROMPT`, `KEY_HELP`, `db_path()`; `AppError`, `Answer`, `Battle`, `Standing`; `clean_answer(text) -> str`; `names_itself(text) -> bool`.

- [ ] **Step 0: Create the project folder files**

The folder `projects/03-arena-clone` already has `README.md` and `notes.py`. Leave `notes.py` alone. Add:

`pytest.ini`:

````ini
[pytest]
pythonpath = .
testpaths = tests
````

Then `mkdir -p tests dev`.

- [ ] **Step 1: Write the failing tests**

`tests/test_config.py`:

````python
from pathlib import Path

from config import KEY_HELP, LABELS, PAIR, PARAMS, SYSTEM_PROMPT, db_path


def test_the_pair_is_two_different_models():
    assert len(PAIR) == 2 and PAIR[0] != PAIR[1]


def test_every_model_in_the_pair_has_a_label_and_request_settings():
    for model in PAIR:
        assert model in LABELS and model in PARAMS
    assert LABELS[PAIR[0]] != LABELS[PAIR[1]]


def test_the_shared_system_prompt_names_no_model():
    text = SYSTEM_PROMPT.lower()
    for model in PAIR:
        assert model.lower() not in text and LABELS[model].lower() not in text


def test_the_key_help_says_where_to_create_a_key():
    assert "console.groq.com" in KEY_HELP and ".env" in KEY_HELP


def test_the_database_path_can_be_set_from_the_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("ARENA_DB", str(tmp_path / "x.db"))
    assert db_path() == tmp_path / "x.db"
    monkeypatch.delenv("ARENA_DB")
    assert db_path().name == "arena.db" and isinstance(db_path(), Path)
````

`tests/test_clean.py`:

````python
from clean import clean_answer


def test_a_normal_answer_is_only_trimmed():
    assert clean_answer("  Hello there.\n") == "Hello there."


def test_a_think_block_is_removed():
    assert clean_answer("<think>let me plan</think>The answer is 4.") == "The answer is 4."


def test_several_think_blocks_and_upper_case_tags_are_removed():
    assert clean_answer("<THINK>a</THINK>One <think>\nb\n</think>Two") == "One Two"


def test_reasoning_that_ends_without_an_opening_tag_is_removed():
    assert clean_answer("planning the answer</think>Final text") == "Final text"


def test_an_unfinished_think_block_removes_the_rest():
    assert clean_answer("Start <think>never finished") == "Start"


def test_none_and_empty_give_an_empty_string():
    assert clean_answer(None) == "" and clean_answer("") == ""
````

`tests/test_leak.py`:

````python
import pytest

from leak import names_itself


@pytest.mark.parametrize(
    "text",
    ["I was created by OpenAI.", "As Qwen, I think so.", "I am ChatGPT-like.", "Built by Alibaba Cloud.", "I come from Tongyi Lab.", "A GPT based model."],
)
def test_an_answer_that_names_its_maker_is_found(text):
    assert names_itself(text)


@pytest.mark.parametrize("text", ["A hash map stores key-value pairs.", "The QWERTY layout is old.", "An open source tool.", "", None])
def test_other_answers_are_not_flagged(text):
    assert not names_itself(text)
````

- [ ] **Step 2: Run the new tests and watch them fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_config.py tests/test_clean.py tests/test_leak.py`

Expected: FAIL, ModuleNotFoundError: No module named 'config'. This is the failure you want: the code does not exist yet.

- [ ] **Step 3: Write the code**

`models.py`:

````python
from dataclasses import dataclass


class AppError(Exception):
    """A known problem with a message that is safe to show to the user."""


@dataclass
class Answer:
    text: str
    truncated: bool = False
    requests_left: int | None = None  # Groq's daily requests left for this model, from the response headers


@dataclass
class Battle:
    id: str
    prompt: str
    model_a: str  # the model shown as Answer A, which is chosen at random for each battle
    model_b: str
    answer_a: str
    answer_b: str
    status: str = "pending"  # pending, voted or void


@dataclass
class Standing:
    model: str
    wins: int
    losses: int
    ties: int
    both_bad: int
    decisive: int  # wins plus losses: ties and "both bad" do not count
    win_rate: float | None
    low: float | None  # 95 percent Wilson interval around the win rate
    high: float | None
````

`config.py`:

````python
"""Every setting in one place."""
import os
from pathlib import Path

PAIR = ("openai/gpt-oss-120b", "qwen/qwen3.8-27b")

LABELS = {
    PAIR[0]: "gpt-oss-120b (OpenAI)",
    PAIR[1]: "Qwen 3.8 27B (Alibaba Cloud)",
}

# Request settings that keep reasoning text out of the answer. Checked against the real API on 2026-12-23:
# with these, neither model returned a reasoning field or <think> tags.
PARAMS = {
    PAIR[0]: {"include_reasoning": False, "reasoning_effort": "low"},
    PAIR[1]: {"reasoning_effort": "none"},
}

MAX_TOKENS = 700
MAX_PROMPT_CHARS = 2000
MIN_DECISIVE_VOTES = 20

# The same for both models. It asks them not to name themselves, because the vote is supposed to be blind.
SYSTEM_PROMPT = (
    "Answer the question directly and helpfully. "
    "Do not say which company made you, what your model name is, or which model family you belong to."
)

KEY_HELP = (
    "No Groq key found. Create one at console.groq.com (API Keys), copy .env.example to .env, "
    "put the key in it and restart the app. Or paste a key in the box."
)


def db_path() -> Path:
    return Path(os.environ.get("ARENA_DB") or Path(__file__).with_name("arena.db"))
````

`clean.py`:

````python
"""Take reasoning text out of an answer, so it cannot give the model away or fill the page."""
import re

_PAIR = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_CLOSE = re.compile(r"</think>", re.IGNORECASE)
_OPEN = re.compile(r"<think>.*", re.DOTALL | re.IGNORECASE)


def clean_answer(text: str | None) -> str:
    text = _PAIR.sub("", text or "")
    text = _CLOSE.split(text)[-1]  # reasoning that ends with no opening tag: keep only what follows it
    text = _OPEN.sub("", text)  # reasoning that never ends: drop the rest
    return text.strip()
````

`leak.py`:

````python
"""Spot an answer that names its own maker. The page then warns that the blind is weaker for that battle."""
import re

_NAMES = re.compile(r"\b(openai|chatgpt|gpt|alibaba|qwen|tongyi)\b", re.IGNORECASE)


def names_itself(text: str | None) -> bool:
    return bool(_NAMES.search(text or ""))
````

- [ ] **Step 4: Run the new tests, then the whole suite**

Run: `../../.venv/bin/python -m pytest -q tests/test_config.py tests/test_clean.py tests/test_leak.py` and then `../../.venv/bin/python -m pytest -q`

Expected: PASS (22 passed), then PASS for the whole suite (22 passed).

No commit here. Plans and code are committed once, at the end, only when you say so.

### Task 2: Head-to-head scoring

A pure function over the saved votes. The expected interval values in the tests are the standard textbook Wilson values, worked out by hand, not read back from this code.

**Files:**
- Create: `scoring.py`
- Test: `tests/test_scoring.py`

**Interfaces:**
- Consumes: `Standing` and `MIN_DECISIVE_VOTES`.
- Produces: `wilson_interval(wins, n) -> (low, high) | None`; `standings(votes, pair) -> dict[str, Standing]`; `verdict(table, labels) -> str`.

- [ ] **Step 1: Write the failing tests**

`tests/test_scoring.py`:

````python
import pytest

from config import LABELS, PAIR
from scoring import standings, verdict, wilson_interval

A, B = PAIR


def vote(choice, shown_a=A, shown_b=B):
    return {"model_a": shown_a, "model_b": shown_b, "choice": choice}


def test_the_wilson_interval_matches_the_standard_reference_values():
    # 8 of 10 and 5 of 10 at 95 percent: the textbook values, worked out by hand, not taken from this code
    low, high = wilson_interval(8, 10)
    assert (round(low, 3), round(high, 3)) == (0.490, 0.943)
    low, high = wilson_interval(5, 10)
    assert (round(low, 3), round(high, 3)) == (0.237, 0.763)
    low, high = wilson_interval(0, 10)
    assert low == pytest.approx(0, abs=1e-9) and round(high, 3) == 0.278


def test_no_decisive_votes_gives_no_interval():
    assert wilson_interval(0, 0) is None


def test_a_vote_for_a_or_b_is_credited_to_the_model_that_was_shown_there():
    table = standings([vote("a"), vote("b", shown_a=B, shown_b=A)], PAIR)  # the second vote: A was shown in position b
    assert (table[A].wins, table[A].losses) == (2, 0)
    assert (table[B].wins, table[B].losses) == (0, 2)


def test_the_position_a_model_wins_for_either_model():
    table = standings([vote("a", shown_a=B, shown_b=A)], PAIR)
    assert table[B].wins == 1 and table[A].losses == 1


def test_ties_and_both_bad_do_not_change_the_win_rate():
    table = standings([vote("tie"), vote("both_bad"), vote("a")], PAIR)
    assert table[A].ties == 1 and table[A].both_bad == 1
    assert table[A].decisive == 1 and table[A].win_rate == 1.0 and table[B].win_rate == 0.0


def test_win_rate_and_interval_for_three_wins_and_one_loss():
    table = standings([vote("a"), vote("a"), vote("a"), vote("b")], PAIR)
    assert table[A].win_rate == 0.75 and table[B].win_rate == 0.25
    # Wilson, 3 of 4 at 95 percent, worked by hand: 0.3006 to 0.9544
    assert (round(table[A].low, 3), round(table[A].high, 3)) == (0.301, 0.954)


def test_no_votes_gives_empty_standings():
    table = standings([], PAIR)
    assert table[A].win_rate is None and table[A].low is None and table[A].decisive == 0


def test_votes_about_other_models_are_ignored():
    table = standings([vote("a", shown_a="x/other", shown_b=B)], PAIR)
    assert table[A].wins == 0 and table[B].losses == 0


def test_the_verdict_asks_for_more_votes_below_twenty():
    table = standings([vote("a")] * 19, PAIR)
    assert "Too few votes" in verdict(table, LABELS) and "19 decisive" in verdict(table, LABELS)


def test_the_verdict_names_a_leader_only_when_the_intervals_do_not_overlap():
    clear = standings([vote("a")] * 18 + [vote("b")] * 2, PAIR)  # 18 of 20 against 2 of 20: 0.699 to 0.972 against 0.028 to 0.301
    assert LABELS[A] in verdict(clear, LABELS) and "do not overlap" in verdict(clear, LABELS)
    close = standings([vote("a")] * 11 + [vote("b")] * 9, PAIR)
    assert verdict(close, LABELS).startswith("No clear winner yet")


def test_the_verdict_says_one_decisive_vote_in_the_singular():
    one = verdict(standings([vote("a")], PAIR), LABELS)
    assert "1 decisive vote," in one and "1 decisive votes" not in one
    assert "0 decisive votes" in verdict(standings([], PAIR), LABELS)
````

- [ ] **Step 2: Run the new tests and watch them fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_scoring.py`

Expected: FAIL, ModuleNotFoundError: No module named 'scoring'. This is the failure you want: the code does not exist yet.

- [ ] **Step 3: Write the code**

`scoring.py`:

````python
"""Head-to-head scoring. A pure function over the saved votes, so it can be tested with hand-worked numbers."""
from math import sqrt

from config import MIN_DECISIVE_VOTES
from models import Standing

Z = 1.96  # 95 percent


def wilson_interval(wins: int, n: int, z: float = Z) -> tuple[float, float] | None:
    """The Wilson score interval for a win rate. None when there are no decisive votes."""
    if n == 0:
        return None
    p = wins / n
    denominator = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denominator
    margin = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return max(0.0, centre - margin), min(1.0, centre + margin)


def standings(votes: list[dict], pair: tuple[str, str]) -> dict[str, Standing]:
    """votes: dicts with model_a, model_b (the order they were shown in) and choice (a, b, tie or both_bad)."""
    count = {model: {"wins": 0, "losses": 0, "ties": 0, "both_bad": 0} for model in pair}
    for vote in votes:
        a, b, choice = vote["model_a"], vote["model_b"], vote["choice"]
        if a not in count or b not in count:
            continue  # a vote about other models is not part of this pair's score
        if choice == "a":
            count[a]["wins"] += 1
            count[b]["losses"] += 1
        elif choice == "b":
            count[b]["wins"] += 1
            count[a]["losses"] += 1
        elif choice == "tie":
            count[a]["ties"] += 1
            count[b]["ties"] += 1
        elif choice == "both_bad":
            count[a]["both_bad"] += 1
            count[b]["both_bad"] += 1
    result = {}
    for model, c in count.items():
        decisive = c["wins"] + c["losses"]
        interval = wilson_interval(c["wins"], decisive)
        result[model] = Standing(
            model=model,
            decisive=decisive,
            win_rate=c["wins"] / decisive if decisive else None,
            low=interval[0] if interval else None,
            high=interval[1] if interval else None,
            **c,
        )
    return result


def verdict(table: dict[str, Standing], labels: dict[str, str], minimum: int = MIN_DECISIVE_VOTES) -> str:
    first, second = table.values()
    decisive = first.decisive  # every decisive vote is a win for one model and a loss for the other
    if decisive < minimum:
        noun = "vote" if decisive == 1 else "votes"
        return f"Too few votes to call a winner: {decisive} decisive {noun}, at least {minimum} needed."
    leader, other = (first, second) if first.wins >= second.wins else (second, first)
    if leader.low > other.high:
        return f"{labels[leader.model]} is ahead, and the two intervals do not overlap."
    return "No clear winner yet: the two intervals overlap."
````

- [ ] **Step 4: Run the new tests, then the whole suite**

Run: `../../.venv/bin/python -m pytest -q tests/test_scoring.py` and then `../../.venv/bin/python -m pytest -q`

Expected: PASS (11 passed), then PASS for the whole suite (33 passed).

No commit here. Plans and code are committed once, at the end, only when you say so.

### Task 3: The SQLite store

Every call opens its own connection, because Gradio runs handlers on different threads. A vote is checked and written in one transaction, so two clicks cannot both count.

**Files:**
- Create: `store.py`
- Test: `tests/test_store.py`

**Interfaces:**
- Consumes: `Battle`, `AppError`.
- Produces: `init(path)`, `create_battle(path, battle)`, `get_battle(path, id) -> Battle | None`, `record_vote(path, id, choice)`, `all_votes(path) -> list[dict]`, `CHOICES`.

- [ ] **Step 1: Write the failing tests**

`tests/test_store.py`:

````python
import threading

import pytest

import store
from models import AppError, Battle


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "arena.db"
    store.init(path)
    return path


def battle(id="b1", status="pending", a="m1", b="m2"):
    return Battle(id=id, prompt="a prompt", model_a=a, model_b=b, answer_a="answer A", answer_b="answer B", status=status)


def test_a_saved_battle_can_be_read_back_exactly(db):
    store.create_battle(db, battle())
    assert store.get_battle(db, "b1") == battle()


def test_an_unknown_battle_is_none(db):
    assert store.get_battle(db, "nope") is None


def test_init_can_run_twice_without_losing_data(db):
    store.create_battle(db, battle())
    store.init(db)
    assert store.get_battle(db, "b1") is not None


def test_a_vote_is_saved_and_marks_the_battle_voted(db):
    store.create_battle(db, battle())
    store.record_vote(db, "b1", "tie")
    assert store.get_battle(db, "b1").status == "voted"
    assert store.all_votes(db) == [{"model_a": "m1", "model_b": "m2", "choice": "tie"}]


def test_a_second_vote_on_the_same_battle_is_refused(db):
    store.create_battle(db, battle())
    store.record_vote(db, "b1", "a")
    with pytest.raises(AppError, match="already voted"):
        store.record_vote(db, "b1", "b")
    assert len(store.all_votes(db)) == 1


def test_an_unknown_battle_cannot_be_voted_on(db):
    with pytest.raises(AppError, match="not found"):
        store.record_vote(db, "nope", "a")


def test_a_void_battle_cannot_be_voted_on(db):
    store.create_battle(db, battle(status="void"))
    with pytest.raises(AppError, match="no answers"):
        store.record_vote(db, "b1", "a")
    assert store.all_votes(db) == []


def test_an_unknown_choice_is_refused_and_nothing_is_saved(db):
    store.create_battle(db, battle())
    with pytest.raises(AppError, match="choose"):
        store.record_vote(db, "b1", "maybe")
    assert store.get_battle(db, "b1").status == "pending"


def test_votes_keep_the_order_the_models_were_shown_in(db):
    store.create_battle(db, battle(id="x", a="m2", b="m1"))
    store.record_vote(db, "x", "a")
    assert store.all_votes(db) == [{"model_a": "m2", "model_b": "m1", "choice": "a"}]


def test_two_threads_voting_on_one_battle_save_exactly_one_vote(db):
    store.create_battle(db, battle())
    barrier = threading.Barrier(2)
    outcomes = []

    def vote():
        barrier.wait()
        try:
            store.record_vote(db, "b1", "a")
            outcomes.append("saved")
        except AppError:
            outcomes.append("refused")

    threads = [threading.Thread(target=vote) for _ in range(2)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(outcomes) == ["refused", "saved"]
    assert len(store.all_votes(db)) == 1


def test_many_threads_can_vote_on_different_battles_without_a_locked_database(db):
    for i in range(20):
        store.create_battle(db, battle(id=f"b{i}"))
    errors = []

    def vote(i):
        try:
            store.record_vote(db, f"b{i}", "a")
        except Exception as e:  # any failure, including "database is locked", fails the test below
            errors.append(repr(e))

    threads = [threading.Thread(target=vote, args=(i,)) for i in range(20)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert errors == [] and len(store.all_votes(db)) == 20
````

- [ ] **Step 2: Run the new tests and watch them fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_store.py`

Expected: FAIL, ModuleNotFoundError: No module named 'store'. This is the failure you want: the code does not exist yet.

- [ ] **Step 3: Write the code**

`store.py`:

````python
"""The SQLite file. Every call opens its own connection, because Gradio runs handlers on different threads."""
import datetime
import sqlite3
from contextlib import closing

from models import AppError, Battle

CHOICES = ("a", "b", "tie", "both_bad")

SCHEMA = """
CREATE TABLE IF NOT EXISTS battles (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    prompt TEXT NOT NULL,
    model_a TEXT NOT NULL,
    model_b TEXT NOT NULL,
    answer_a TEXT NOT NULL,
    answer_b TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'voted', 'void'))
);
CREATE TABLE IF NOT EXISTS votes (
    battle_id TEXT PRIMARY KEY REFERENCES battles(id),
    choice TEXT NOT NULL CHECK (choice IN ('a', 'b', 'tie', 'both_bad')),
    voted_at TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _connect(path) -> sqlite3.Connection:
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)  # isolation_level=None: we start transactions ourselves
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init(path) -> None:
    with closing(_connect(path)) as conn:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.executescript(SCHEMA)


def create_battle(path, battle: Battle) -> None:
    with closing(_connect(path)) as conn:
        conn.execute(
            "INSERT INTO battles (id, created_at, prompt, model_a, model_b, answer_a, answer_b, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (battle.id, _now(), battle.prompt, battle.model_a, battle.model_b, battle.answer_a, battle.answer_b, battle.status),
        )


def get_battle(path, battle_id: str) -> Battle | None:
    with closing(_connect(path)) as conn:
        row = conn.execute("SELECT * FROM battles WHERE id = ?", (battle_id,)).fetchone()
    if row is None:
        return None
    return Battle(row["id"], row["prompt"], row["model_a"], row["model_b"], row["answer_a"], row["answer_b"], row["status"])


def record_vote(path, battle_id: str, choice: str) -> None:
    """Save one vote for one battle. The check and the write happen in one transaction, so two clicks cannot both count."""
    if choice not in CHOICES:
        raise AppError("choose A is better, B is better, Tie or Both bad")
    with closing(_connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            row = conn.execute("SELECT status FROM battles WHERE id = ?", (battle_id,)).fetchone()
            if row is None:
                raise AppError("this battle was not found, start a new one")
            if row["status"] == "void":
                raise AppError("this battle has no answers to vote on, start a new one")
            if row["status"] == "voted":
                raise AppError("this battle was already voted on, start a new one")
            conn.execute("INSERT INTO votes (battle_id, choice, voted_at) VALUES (?, ?, ?)", (battle_id, choice, _now()))
            conn.execute("UPDATE battles SET status = 'voted' WHERE id = ?", (battle_id,))
            conn.execute("COMMIT")
        except BaseException:
            conn.execute("ROLLBACK")
            raise


def all_votes(path) -> list[dict]:
    with closing(_connect(path)) as conn:
        rows = conn.execute(
            "SELECT b.model_a, b.model_b, v.choice FROM votes v JOIN battles b ON b.id = v.battle_id ORDER BY v.voted_at, v.rowid"
        ).fetchall()
    return [dict(row) for row in rows]
````

- [ ] **Step 4: Run the new tests, then the whole suite**

Run: `../../.venv/bin/python -m pytest -q tests/test_store.py` and then `../../.venv/bin/python -m pytest -q`

Expected: PASS (11 passed), then PASS for the whole suite (44 passed).

No commit here. Plans and code are committed once, at the end, only when you say so.

### Task 4: The Groq client

The only module that talks to Groq. It sends the shared system prompt, the answer cap and the model's own reasoning settings, reads the daily requests left from the response headers, and turns every provider error into a fixed message that cannot contain the key.

**Files:**
- Create: `groq_client.py`
- Test: `tests/test_groq_client.py`

**Interfaces:**
- Consumes: `LABELS`, `MAX_TOKENS`, `PARAMS`, `SYSTEM_PROMPT`, `KEY_HELP`, `Answer`, `AppError`.
- Produces: `make_client(key)`, `list_models(key, client=None) -> list[str]`, `ask(model, prompt, key, client=None) -> Answer`.

- [ ] **Step 1: Write the failing tests**

`tests/test_groq_client.py`:

````python
from types import SimpleNamespace

import httpx
import openai
import pytest

from config import LABELS, MAX_TOKENS, PAIR, PARAMS, SYSTEM_PROMPT
from groq_client import ask, list_models
from models import AppError

SECRET = "gsk_secret_123"


def chat_client(content="an answer", finish="stop", headers=None, error=None):
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        if error is not None:
            raise error
        response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content), finish_reason=finish)])
        return SimpleNamespace(headers=headers if headers is not None else {}, parse=lambda: response)

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(with_raw_response=SimpleNamespace(create=create))))
    client.calls = calls
    return client


def models_client(ids=(), error=None):
    def listing():
        if error is not None:
            raise error
        return SimpleNamespace(data=[SimpleNamespace(id=i) for i in ids])

    return SimpleNamespace(models=SimpleNamespace(list=listing))


def status_error(cls, status):
    response = httpx.Response(status, request=httpx.Request("POST", "https://example.test"))
    return cls(f"boom {SECRET}", response=response, body=None)


def test_a_question_goes_out_with_the_shared_system_prompt_the_cap_and_the_models_own_settings():
    client = chat_client()
    ask(PAIR[1], "What is a hash map?", "key", client=client)
    call = client.calls[0]
    assert call["model"] == PAIR[1]
    assert call["messages"] == [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": "What is a hash map?"}]
    assert call["max_completion_tokens"] == MAX_TOKENS
    assert call["extra_body"] == PARAMS[PAIR[1]]


def test_each_model_gets_its_own_reasoning_settings():
    first, second = chat_client(), chat_client()
    ask(PAIR[0], "q", "key", client=first)
    ask(PAIR[1], "q", "key", client=second)
    assert first.calls[0]["extra_body"] == {"include_reasoning": False, "reasoning_effort": "low"}
    assert second.calls[0]["extra_body"] == {"reasoning_effort": "none"}


def test_the_answer_carries_the_text_and_the_requests_left_from_the_headers():
    answer = ask(PAIR[0], "q", "key", client=chat_client("hello", headers={"x-ratelimit-remaining-requests": "66"}))
    assert (answer.text, answer.truncated, answer.requests_left) == ("hello", False, 66)


def test_a_missing_or_odd_header_means_unknown_not_a_crash():
    assert ask(PAIR[0], "q", "key", client=chat_client()).requests_left is None
    assert ask(PAIR[0], "q", "key", client=chat_client(headers={"x-ratelimit-remaining-requests": "soon"})).requests_left is None


def test_an_answer_cut_at_the_length_cap_is_marked_truncated():
    assert ask(PAIR[0], "q", "key", client=chat_client(finish="length")).truncated is True


@pytest.mark.parametrize("content", [None, "", "   \n"])
def test_an_empty_answer_is_an_error_that_names_the_model(content):
    with pytest.raises(AppError, match="empty answer") as info:
        ask(PAIR[0], "q", "key", client=chat_client(content))
    assert LABELS[PAIR[0]] in str(info.value)


def test_a_blank_key_is_refused_before_any_request():
    client = chat_client()
    with pytest.raises(AppError, match="console.groq.com"):
        ask(PAIR[0], "q", "  ", client=client)
    assert client.calls == []


@pytest.mark.parametrize(
    "error, fragment",
    [
        (status_error(openai.AuthenticationError, 401), "rejected the API key"),
        (status_error(openai.RateLimitError, 429), "rate limit"),
        (status_error(openai.NotFoundError, 404), "not available for this key"),
        (status_error(openai.PermissionDeniedError, 403), "not available for this key"),
        (openai.APITimeoutError(request=httpx.Request("POST", "https://example.test")), "took too long"),
        (openai.APIConnectionError(request=httpx.Request("POST", "https://example.test")), "could not reach Groq"),
        (status_error(openai.InternalServerError, 500), "status 500"),
    ],
)
def test_provider_errors_become_fixed_messages_that_never_contain_the_key(error, fragment):
    with pytest.raises(AppError) as info:
        ask(PAIR[0], "q", "key", client=chat_client(error=error))
    assert fragment in str(info.value)
    assert SECRET not in str(info.value) and "boom" not in str(info.value)


def test_the_model_list_returns_the_ids():
    assert list_models("key", client=models_client(["a", "b"])) == ["a", "b"]


def test_a_model_list_failure_is_a_fixed_message_too():
    with pytest.raises(AppError, match="rejected the API key") as info:
        list_models("key", client=models_client(error=status_error(openai.AuthenticationError, 401)))
    assert SECRET not in str(info.value)


def test_listing_models_with_no_key_explains_how_to_get_one():
    with pytest.raises(AppError, match="console.groq.com"):
        list_models("", client=models_client())
````

- [ ] **Step 2: Run the new tests and watch them fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_groq_client.py`

Expected: FAIL, ModuleNotFoundError: No module named 'groq_client'. This is the failure you want: the code does not exist yet.

- [ ] **Step 3: Write the code**

`groq_client.py`:

````python
"""The only module that talks to Groq. Provider errors become fixed messages: the raw SDK error can echo part of the key."""
import openai
from openai import OpenAI

from config import KEY_HELP, LABELS, MAX_TOKENS, PARAMS, SYSTEM_PROMPT
from models import Answer, AppError

BASE_URL = "https://api.groq.com/openai/v1"


def make_client(api_key: str) -> OpenAI:
    return OpenAI(api_key=api_key.strip(), base_url=BASE_URL, max_retries=0, timeout=60)


def _translate(error: openai.OpenAIError, label: str) -> AppError:
    if isinstance(error, openai.AuthenticationError):
        return AppError("Groq rejected the API key, check the key and try again")
    if isinstance(error, openai.RateLimitError):
        return AppError(f"{label} hit Groq's rate limit. Wait a minute, or try tomorrow if the daily limit is used up")
    if isinstance(error, (openai.NotFoundError, openai.PermissionDeniedError)):
        return AppError(f"{label} is not available for this key")
    if isinstance(error, openai.APITimeoutError):
        return AppError(f"{label} took too long to answer (60 second limit)")
    if isinstance(error, openai.APIConnectionError):
        return AppError("could not reach Groq, check your internet")
    if isinstance(error, openai.APIStatusError):
        return AppError(f"{label} returned an error (status {error.status_code})")
    return AppError(f"the request to {label} failed ({type(error).__name__})")


def _requests_left(headers) -> int | None:
    value = headers.get("x-ratelimit-remaining-requests")
    return int(value) if value is not None and str(value).isdigit() else None


def list_models(api_key: str, client=None) -> list[str]:
    if not api_key or not api_key.strip():
        raise AppError(KEY_HELP)
    client = client or make_client(api_key)
    try:
        return [model.id for model in client.models.list().data]
    except openai.OpenAIError as e:
        raise _translate(e, "Groq") from None


def ask(model: str, prompt: str, api_key: str, client=None) -> Answer:
    """One prompt to one model. Same system prompt and answer cap for every model."""
    label = LABELS.get(model, model)
    if not api_key or not api_key.strip():
        raise AppError(KEY_HELP)
    client = client or make_client(api_key)
    try:
        raw = client.chat.completions.with_raw_response.create(
            model=model,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
            max_completion_tokens=MAX_TOKENS,
            extra_body=PARAMS.get(model, {}),
        )
        response = raw.parse()
    except openai.OpenAIError as e:
        raise _translate(e, label) from None
    choice = response.choices[0]
    text = choice.message.content
    if not text or not text.strip():
        raise AppError(f"{label} returned an empty answer")
    return Answer(text=text, truncated=choice.finish_reason == "length", requests_left=_requests_left(raw.headers))
````

- [ ] **Step 4: Run the new tests, then the whole suite**

Run: `../../.venv/bin/python -m pytest -q tests/test_groq_client.py` and then `../../.venv/bin/python -m pytest -q`

Expected: PASS (19 passed), then PASS for the whole suite (63 passed).

No commit here. Plans and code are committed once, at the end, only when you say so.

### Task 5: One battle, from start to vote

The orchestration. The model calls, the model list and the random choice are passed in, so the tests control all three. A failed or empty answer saves a `void` battle and raises, so nothing can be voted on or counted.

**Files:**
- Create: `arena.py`
- Test: `tests/test_arena.py`

**Interfaces:**
- Consumes: `store`, `clean_answer`, `names_itself`, `standings`, `verdict`, `ask`, `list_models`, `PAIR`, `LABELS`.
- Produces: `start_battle(prompt, key, db, *, ask, list_models, rng) -> Started`; `cast_vote(battle_id, choice, db) -> Reveal`; the dataclasses `Started` and `Reveal`.

- [ ] **Step 1: Write the failing tests**

`tests/test_arena.py`:

````python
import threading

import pytest

import store
from arena import cast_vote, start_battle
from config import LABELS, MAX_PROMPT_CHARS, PAIR
from models import Answer, AppError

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
````

- [ ] **Step 2: Run the new tests and watch them fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_arena.py`

Expected: FAIL, ModuleNotFoundError: No module named 'arena'. This is the failure you want: the code does not exist yet.

- [ ] **Step 3: Write the code**

`arena.py`:

````python
"""One battle from start to vote. The model calls and the random choice are passed in, so tests need neither network nor luck."""
import random
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import store
from clean import clean_answer
from config import KEY_HELP, LABELS, MAX_PROMPT_CHARS, PAIR
from groq_client import ask as groq_ask
from groq_client import list_models as groq_list_models
from leak import names_itself
from models import AppError, Battle, Standing
from scoring import standings, verdict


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
````

- [ ] **Step 4: Run the new tests, then the whole suite**

Run: `../../.venv/bin/python -m pytest -q tests/test_arena.py` and then `../../.venv/bin/python -m pytest -q`

Expected: PASS (17 passed), then PASS for the whole suite (80 passed).

No commit here. Plans and code are committed once, at the end, only when you say so.

### Task 6: The page HTML

Pure functions from data to HTML. Everything that came from a model or from the user goes through `escape()`. The score table sits in its own scroll box, and its expected percentages are worked by hand in the tests.

**Files:**
- Create: `view.py`
- Test: `tests/test_view.py`

**Interfaces:**
- Consumes: `Standing`, `MAX_TOKENS`, `Started`/`Reveal` attributes.
- Produces: `render_empty_html()`, `render_progress_html()`, `render_error_html(msg)`, `render_answers_html(a, b)`, `render_notice_html(started)`, `render_reveal_html(reveal)`, `render_scoreboard_html(table, verdict, labels)`.

- [ ] **Step 1: Write the failing tests**

`tests/test_view.py`:

````python
from types import SimpleNamespace

from config import LABELS, PAIR
from models import Standing
from scoring import standings
from view import (
    render_answers_html,
    render_empty_html,
    render_error_html,
    render_notice_html,
    render_progress_html,
    render_reveal_html,
    render_scoreboard_html,
)

A, B = PAIR


def started(leak=False, truncated=False, left=None):
    return SimpleNamespace(leak_notice=leak, truncated=truncated, battles_left=left)


def reveal(choice="a", label_a="Model One", label_b="Model Two"):
    return SimpleNamespace(choice=choice, label_a=label_a, label_b=label_b)


def test_answer_text_is_escaped_so_a_model_cannot_inject_html():
    html = render_answers_html("<script>alert(1)</script>", "<b>bold</b> & more")
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "<b>" not in html and "&lt;b&gt;bold&lt;/b&gt; &amp; more" in html


def test_two_answers_are_shown_side_by_side_with_their_letters_and_line_breaks():
    html = render_answers_html("first\nsecond", "other")
    assert html.count('class="arena-card arena-answer"') == 2
    assert "Answer A" in html and "Answer B" in html and "first<br>second" in html


def test_the_notice_lists_only_what_applies():
    assert render_notice_html(started()) == ""
    assert "may name the model" in render_notice_html(started(leak=True))
    assert "cut at the length cap of 700" in render_notice_html(started(truncated=True))
    assert "Battles left today at your Groq limit: 66." in render_notice_html(started(left=66))


def test_the_reveal_names_both_models_and_repeats_the_choice():
    html = render_reveal_html(reveal("tie", "Model <One>", "Model Two"))
    assert "You chose: Tie." in html
    assert "Answer A was <strong>Model &lt;One&gt;</strong>" in html and "Answer B was <strong>Model Two</strong>" in html


def test_the_scoreboard_shows_rates_with_their_intervals():
    votes = [{"model_a": A, "model_b": B, "choice": "a"}] * 3 + [{"model_a": A, "model_b": B, "choice": "b"}]
    html = render_scoreboard_html(standings(votes, PAIR), "Too few votes to call a winner", LABELS)
    # Wilson 95 percent, worked by hand: 3 of 4 is 30% to 95%, 1 of 4 is 5% to 70%
    assert "75% (30% to 95%)" in html and "25% (5% to 70%)" in html
    assert LABELS[A] in html and LABELS[B] in html
    assert "Too few votes to call a winner" in html and "your votes only" in html


def test_the_scoreboard_says_so_when_there_are_no_decisive_votes():
    empty = {m: Standing(m, 0, 0, 0, 0, 0, None, None, None) for m in PAIR}
    assert "no decisive votes yet" in render_scoreboard_html(empty, "v", LABELS)


def test_errors_are_alerts_start_with_a_capital_end_with_a_stop_and_are_escaped():
    html = render_error_html("the <b>model</b> failed")
    assert 'role="alert"' in html and "The &lt;b&gt;model&lt;/b&gt; failed." in html and "<b>" not in html


def test_progress_is_announced_politely_and_the_empty_state_explains_the_steps():
    assert 'aria-live="polite"' in render_progress_html()
    empty = render_empty_html()
    assert empty.count("<li>") == 3 and "not told which model" in empty


def test_the_score_table_sits_in_its_own_scroll_box_so_it_cannot_widen_the_page():
    votes = [{"model_a": A, "model_b": B, "choice": "a"}]
    html = render_scoreboard_html(standings(votes, PAIR), "v", LABELS)
    assert '<div class="arena-table-wrap"><table class="arena-table">' in html and "</table></div>" in html
````

- [ ] **Step 2: Run the new tests and watch them fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_view.py`

Expected: FAIL, ModuleNotFoundError: No module named 'view'. This is the failure you want: the code does not exist yet.

- [ ] **Step 3: Write the code**

`view.py`:

````python
"""Pure functions that turn data into HTML. Nothing from a model or from the user goes into HTML without escape()."""
from html import escape

from config import MAX_TOKENS
from models import Standing

CHOICE_TEXT = {
    "a": "You chose: Answer A is better.",
    "b": "You chose: Answer B is better.",
    "tie": "You chose: Tie.",
    "both_bad": "You chose: Both bad.",
}


def _text(value: str) -> str:
    return escape(value).replace("\n", "<br>")


def _sentence(message: str) -> str:
    message = message.strip()
    message = message[:1].upper() + message[1:]
    return message if message.endswith((".", "!", "?")) else message + "."


def _percent(value: float) -> str:
    return f"{round(value * 100)}%"


def render_empty_html() -> str:
    return (
        '<section class="arena-card" aria-label="How it works"><h2>How it works</h2><ol>'
        "<li>Type a prompt.</li>"
        "<li>Two real models answer it. You are not told which model wrote which answer.</li>"
        "<li>Vote for the better answer, then see who wrote what and the score so far.</li>"
        "</ol></section>"
    )


def render_progress_html() -> str:
    return (
        '<section class="arena-card" aria-live="polite" aria-label="Progress"><h2>In progress</h2>'
        "<p>Asking both models. This takes a few seconds.</p></section>"
    )


def render_error_html(message: str) -> str:
    return f'<section class="arena-card arena-error" role="alert"><h2>That did not work</h2><p>{escape(_sentence(message))}</p></section>'


def render_answers_html(answer_a: str, answer_b: str) -> str:
    def card(letter: str, text: str) -> str:
        return f'<article class="arena-card arena-answer" aria-label="Answer {letter}"><h3>Answer {letter}</h3><div class="arena-text">{_text(text)}</div></article>'

    return f'<section class="arena-grid" aria-label="The two answers">{card("A", answer_a)}{card("B", answer_b)}</section>'


def render_notice_html(started) -> str:
    notes = []
    if started.leak_notice:
        notes.append("One answer may name the model that wrote it. If you can tell which one, the blind is weaker for this battle.")
    if started.truncated:
        notes.append(f"An answer was cut at the length cap of {MAX_TOKENS} tokens.")
    if started.battles_left is not None:
        notes.append(f"Battles left today at your Groq limit: {started.battles_left}.")
    return "".join(f'<p class="arena-note">{escape(note)}</p>' for note in notes)


def render_reveal_html(reveal) -> str:
    return (
        '<section class="arena-card arena-reveal" aria-label="The reveal"><h2>The reveal</h2>'
        f"<p>{escape(CHOICE_TEXT[reveal.choice])}</p>"
        f"<p>Answer A was <strong>{escape(reveal.label_a)}</strong>. Answer B was <strong>{escape(reveal.label_b)}</strong>.</p></section>"
    )


def render_scoreboard_html(table: dict[str, Standing], verdict_text: str, labels: dict[str, str]) -> str:
    rows = []
    for model, s in table.items():
        rate = "no decisive votes yet" if s.win_rate is None else f"{_percent(s.win_rate)} ({_percent(s.low)} to {_percent(s.high)})"
        rows.append(
            f'<tr><th scope="row">{escape(labels.get(model, model))}</th>'
            f"<td>{s.wins}</td><td>{s.losses}</td><td>{s.ties}</td><td>{s.both_bad}</td><td>{escape(rate)}</td></tr>"
        )
    return (
        '<section class="arena-card" aria-label="Score so far"><h2>Score so far</h2>'
        '<p class="arena-note">These are your votes only, so the score shows your taste, not a general ranking.</p>'
        '<div class="arena-table-wrap"><table class="arena-table"><thead><tr><th scope="col">Model</th><th scope="col">Wins</th><th scope="col">Losses</th>'
        '<th scope="col">Ties</th><th scope="col">Both bad</th><th scope="col">Win rate (95% interval)</th></tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table></div>"
        f'<p class="arena-verdict">{escape(verdict_text)}</p></section>'
    )
````

- [ ] **Step 4: Run the new tests, then the whole suite**

Run: `../../.venv/bin/python -m pytest -q tests/test_view.py` and then `../../.venv/bin/python -m pytest -q`

Expected: PASS (9 passed), then PASS for the whole suite (89 passed).

No commit here. Plans and code are committed once, at the end, only when you say so.

### Task 7: The button handlers

What the buttons call. Every outcome becomes HTML, an unexpected error is shown as a generic message and only its type is logged, and nothing yielded before the vote names a model. The vote buttons start hidden and appear only when a battle has answers.

**Files:**
- Create: `handlers.py`
- Test: `tests/test_handlers.py`

**Interfaces:**
- Consumes: `arena.start_battle`, `arena.cast_vote`, the `view` functions, `LABELS`.
- Produces: `make_handlers(db, ask, list_models, rng, env=None) -> (battle, vote)`. `battle(prompt, key_box)` yields `(status, answers, votes_row, battle_id, reveal)`. `vote(choice, battle_id)` returns `(status, votes_row, reveal)`.

- [ ] **Step 1: Write the failing tests**

`tests/test_handlers.py`:

````python
import pytest

import store
from config import LABELS, PAIR
from handlers import make_handlers
from models import Answer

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
    from models import AppError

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
````

- [ ] **Step 2: Run the new tests and watch them fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_handlers.py`

Expected: FAIL, ModuleNotFoundError: No module named 'handlers'. This is the failure you want: the code does not exist yet.

- [ ] **Step 3: Write the code**

`handlers.py`:

````python
"""The functions the buttons call. They turn every outcome into HTML and never show the text of an unexpected error."""
import logging
import os

import gradio as gr

import arena
from config import LABELS
from models import AppError
from view import (
    render_answers_html,
    render_error_html,
    render_notice_html,
    render_progress_html,
    render_reveal_html,
    render_scoreboard_html,
)

log = logging.getLogger("ai_arena_clone")


def make_handlers(db, ask, list_models, rng, env=None):
    """Returns (battle, vote). The model calls, the random choice and the environment are passed in, so tests control all three."""
    env = os.environ if env is None else env

    def battle(prompt, key_box):
        """Generator: yields (status, answers, votes_row, battle_id, reveal)."""
        hidden = gr.update(visible=False)
        yield render_progress_html(), "", hidden, "", ""
        key = (key_box or "").strip() or (env.get("GROQ_API_KEY") or "").strip()
        try:
            started = arena.start_battle(prompt, key, db, ask=ask, list_models=list_models, rng=rng)
        except AppError as e:
            yield render_error_html(str(e)), "", hidden, "", ""
            return
        except Exception as e:  # the text of an unexpected error could contain the key, so only its type is logged
            log.error("unexpected %s in battle", type(e).__name__)
            yield render_error_html("Something went wrong. Please try again."), "", hidden, "", ""
            return
        yield (
            render_notice_html(started),
            render_answers_html(started.answer_a, started.answer_b),
            gr.update(visible=True),
            started.battle_id,
            "",
        )

    def vote(choice, battle_id):
        """Returns (status, votes_row, reveal). The battle id is the only thing the browser sends besides the choice."""
        hidden = gr.update(visible=False)
        if not battle_id:
            return render_error_html("Start a battle first."), hidden, ""
        try:
            reveal = arena.cast_vote(battle_id, choice, db)
        except AppError as e:
            return render_error_html(str(e)), hidden, ""
        except Exception as e:
            log.error("unexpected %s in vote", type(e).__name__)
            return render_error_html("Something went wrong. Please try again."), hidden, ""
        return "", hidden, render_reveal_html(reveal) + render_scoreboard_html(reveal.standings, reveal.verdict, LABELS)

    return battle, vote
````

- [ ] **Step 4: Run the new tests, then the whole suite**

Run: `../../.venv/bin/python -m pytest -q tests/test_handlers.py` and then `../../.venv/bin/python -m pytest -q`

Expected: PASS (9 passed), then PASS for the whole suite (98 passed).

No commit here. Plans and code are committed once, at the end, only when you say so.

### Task 8: The page, its look and the end-to-end test

The Gradio layout, the Studio look copied unchanged from project 02, and the rules for the Arena page. The end-to-end tests start the real app and call it as a browser does.

**Files:**
- Create: `arena_css.py`, `ui.py`, `app.py`
- Copy: `tokens.py` and `theme.py` from `../02-website-summarizer/`, and `tests/test_tokens.py`
- Test: `tests/test_ui.py`, `tests/test_app_e2e.py`

**Interfaces:**
- Consumes: `make_handlers`, `render_empty_html`, `groq_client.ask`, `groq_client.list_models`, `db_path`.
- Produces: `build_app(ask, list_models, db, rng, env) -> gr.Blocks`; `launch_kwargs()`; `main()`.

- [ ] **Step 0: Copy the look from project 02**

Run: `cp ../02-website-summarizer/tokens.py ../02-website-summarizer/theme.py . && cp ../02-website-summarizer/tests/test_tokens.py tests/`

These three files are copied as they are. `tokens.py` has the colours and checks their contrast, `theme.py` has the base CSS and the banner. The Arena page adds its own rules in `arena_css.py` and never repeats a colour value.

- [ ] **Step 1: Write the failing tests**

`tests/test_ui.py`:

````python
import json
import re

from arena_css import ARENA_CSS
from config import LABELS, PAIR
from ui import FOOTER_HTML, HEADER_HTML, build_app
from view import render_empty_html


def parts(demo):
    config = demo.get_config_file()
    return {c["props"]["elem_id"]: c for c in config["components"] if c["props"].get("elem_id")}


def test_the_prompt_box_and_the_optional_key_box_are_labelled_and_the_key_is_masked():
    found = parts(build_app())
    assert found["prompt"]["props"]["label"] == "Your prompt"
    assert found["api-key"]["props"]["type"] == "password" and "optional" in found["api-key"]["props"]["label"]


def test_start_battle_is_the_primary_button():
    assert parts(build_app())["battle"]["props"]["variant"] == "primary"


def test_there_are_four_vote_buttons_and_they_start_hidden():
    found = parts(build_app())
    labels = [found[f"vote-{c}"]["props"]["value"] for c in ("a", "b", "tie", "both_bad")]
    assert labels == ["A is better", "B is better", "Tie", "Both bad"]
    assert found["votes"]["props"]["visible"] is False


def test_the_page_starts_with_the_how_it_works_card_and_an_empty_reveal():
    found = parts(build_app())
    assert found["answers"]["props"]["value"] == render_empty_html() and found["reveal"]["props"]["value"] == ""


def test_the_page_config_never_contains_a_model_name():
    text = json.dumps(build_app().get_config_file(), default=str).lower()
    for model in PAIR:
        assert model.lower() not in text and LABELS[model].lower() not in text
    assert "gpt-oss" not in text and "qwen" not in text and "alibaba" not in text


def test_the_brand_is_the_one_top_level_heading_and_analytics_are_off():
    assert HEADER_HTML.count("<h1") == 1 and "AI Arena Clone" in HEADER_HTML.split("</h1>")[0]
    assert build_app().get_config_file().get("analytics_enabled") is False


def test_the_footer_states_the_privacy_and_blind_limits():
    assert "not saved" in FOOTER_HTML and "name itself" in FOOTER_HTML


def test_the_arena_css_uses_colours_only_through_the_token_variables():
    assert not re.findall(r"#[0-9a-fA-F]{3,6}\b", ARENA_CSS)
    assert "var(--ptw-" in ARENA_CSS


def test_the_answers_stack_on_a_phone():
    assert "@media (max-width: 760px)" in ARENA_CSS and ".arena-grid { grid-template-columns: minmax(0, 1fr); }" in ARENA_CSS


def test_the_score_table_scrolls_inside_its_box_and_has_no_heavy_borders():
    assert ".arena-table-wrap { overflow-x: auto; }" in ARENA_CSS
    assert ".arena-card { " in ARENA_CSS and "min-width: 0" in ARENA_CSS
    assert ".arena-table tr { border: none !important; }" in ARENA_CSS  # the dark lines are drawn on the rows
    assert "border-left: none !important" in ARENA_CSS  # Gradio draws dark table borders by default, and its rule is stronger than a plain one


def test_the_result_areas_do_not_take_their_width_from_their_content():
    """On a phone the wide score table made Gradio's outer boxes wider than the screen. contain: inline-size stops that."""
    for selector in ("#answers", "#reveal", "#status"):
        assert f"{selector} {{ contain: inline-size; }}" in ARENA_CSS or f"{selector}, " in ARENA_CSS
    assert "contain: inline-size" in ARENA_CSS


def test_the_browser_tab_title_is_the_app_name():
    assert build_app().title == "AI Arena Clone"
````

`tests/test_app_e2e.py`:

````python
"""Start the real app in this process, call it the way a browser does, and check what comes back.

The client returns only the values it can carry: /battle gives (status, answers, reveal) and a vote gives (status, reveal).
Whether the vote buttons are shown is checked in test_handlers.py and in the real browser (dev/browser_check.py)."""
import json

import pytest
from gradio_client import Client

import store
from app import launch_kwargs
from config import LABELS, PAIR
from models import Answer, AppError
from ui import build_app

KEY = "gsk_secret_e2e_123"


class Coin:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


def fake_ask(fail=None):
    def ask(model, prompt, api_key):
        if fail and model in fail:
            raise AppError(fail[model])
        return Answer(text=f"answer number {PAIR.index(model) + 1} to: {prompt}", requests_left=40)

    return ask


@pytest.fixture
def start(tmp_path):
    servers = []

    def _start(ask=None, coin=0.9):
        demo = build_app(ask=ask or fake_ask(), list_models=lambda key: list(PAIR), db=tmp_path / "arena.db", rng=Coin(coin), env={"GROQ_API_KEY": KEY})
        _, url, _ = demo.launch(prevent_thread_lock=True, quiet=True, **launch_kwargs())
        servers.append(demo)
        return demo, Client(url, verbose=False), tmp_path / "arena.db"

    yield _start
    for demo in servers:
        demo.close()


def test_a_full_battle_from_prompt_to_reveal_and_score(start):
    _, client, db = start()
    status, answers, reveal = client.predict("Explain hash maps", "", api_name="/battle")
    assert "answer number 1 to: Explain hash maps" in answers and "answer number 2 to: Explain hash maps" in answers
    assert "Battles left today at your Groq limit: 40." in status and reveal == ""
    status, reveal = client.predict(api_name="/vote_a")
    assert f"Answer A was <strong>{LABELS[PAIR[0]]}</strong>" in reveal and f"Answer B was <strong>{LABELS[PAIR[1]]}</strong>" in reveal
    assert "Score so far" in reveal and "Too few votes to call a winner" in reveal
    assert store.all_votes(db) == [{"model_a": PAIR[0], "model_b": PAIR[1], "choice": "a"}]


def test_when_the_position_is_swapped_a_vote_for_a_counts_for_the_other_model(start):
    _, client, db = start(coin=0.1)
    client.predict("q", "", api_name="/battle")
    _, reveal = client.predict(api_name="/vote_a")
    assert f"Answer A was <strong>{LABELS[PAIR[1]]}</strong>" in reveal
    assert store.all_votes(db) == [{"model_a": PAIR[1], "model_b": PAIR[0], "choice": "a"}]


def test_nothing_before_the_vote_names_a_model_in_the_battle_results_or_the_page(start):
    demo, client, _ = start()
    shown = json.dumps(client.predict("Who are you?", "", api_name="/battle")) + json.dumps(demo.get_config_file(), default=str)
    for model in PAIR:
        assert model not in shown and LABELS[model] not in shown
    assert "gpt-oss" not in shown.lower() and "qwen" not in shown.lower()


def test_a_second_vote_is_refused_and_counts_once(start):
    _, client, db = start()
    client.predict("q", "", api_name="/battle")
    client.predict(api_name="/vote_a")
    status, reveal = client.predict(api_name="/vote_b")
    assert 'role="alert"' in status and "already voted" in status and reveal == ""
    assert len(store.all_votes(db)) == 1


def test_a_failing_model_gives_an_alert_and_no_vote_is_possible(start):
    _, client, db = start(ask=fake_ask(fail={PAIR[1]: "Qwen 3.8 27B (Alibaba Cloud) hit Groq's rate limit"}))
    status, answers, reveal = client.predict("q", "", api_name="/battle")
    assert 'role="alert"' in status and "rate limit" in status and answers == ""
    status, _ = client.predict(api_name="/vote_a")
    assert "Start a battle first" in status
    assert store.all_votes(db) == []


def test_the_key_is_never_in_the_page_config_the_answers_the_logs_or_the_database(start, capfd):
    demo, client, db = start()
    results = json.dumps(client.predict("q", "", api_name="/battle")) + json.dumps(client.predict(api_name="/vote_tie"))
    logs = capfd.readouterr()
    assert KEY not in results and KEY not in json.dumps(demo.get_config_file(), default=str)
    assert KEY not in logs.out and KEY not in logs.err and KEY.encode() not in db.read_bytes()


def test_launch_settings_turn_off_the_api_footer_and_include_the_arena_styles():
    settings = launch_kwargs()
    assert settings["footer_links"] == [] and settings["show_error"] is False
    assert ".arena-grid" in settings["css"] and ".ptw-banner" in settings["css"]
````

- [ ] **Step 2: Run the new tests and watch them fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_ui.py tests/test_app_e2e.py`

Expected: FAIL, ModuleNotFoundError: No module named 'arena_css'. This is the failure you want: the code does not exist yet.

- [ ] **Step 3: Write the code**

`arena_css.py`:

````python
"""The rules that belong to the Arena page. The base look (colours, banner, fonts) is theme.py, copied from project 02.
Colours come only from the token variables, never raw hex values."""

ARENA_CSS = """
.gradio-container { max-width: 1040px !important; }
.ptw-banner { border-radius: 16px; margin-bottom: 8px; }

/* inputs */
#prompt, #api-key { border: 1px solid var(--ptw-border-control) !important; border-radius: 10px !important; background: var(--ptw-surface); }
#prompt:focus-within, #api-key:focus-within { outline: 3px solid var(--ptw-accent); outline-offset: 2px; }
#key-box button { min-height: 44px; }

/* the Start battle button */
#battle { min-height: 54px; border-radius: 12px; font-size: 17px; font-weight: 700; background: linear-gradient(100deg, var(--ptw-banner-start), var(--ptw-banner-end)) !important; box-shadow: 0 3px 0 var(--ptw-accent-hover); transition: transform 120ms ease, box-shadow 120ms ease; }
#battle:hover { transform: translateY(-1px); }
#battle:active { transform: translateY(2px); box-shadow: 0 1px 0 var(--ptw-accent-hover); }

/* the result areas take their width from the page, not from their content (a wide score table made the phone page scroll sideways) */
#answers, #reveal, #status { contain: inline-size; }

/* the two answers */
.arena-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
.arena-card { min-width: 0; background: var(--ptw-surface); border: 1px solid var(--ptw-border-soft); border-radius: 14px; padding: 20px 24px; margin: 0 0 12px; }
.arena-card h2 { font-family: var(--ptw-serif); font-size: 22px; margin: 0 0 8px; }
.arena-card h3 { font-family: var(--ptw-serif); font-size: 18px; margin: 0 0 8px; }
.arena-card ol { margin: 0; padding-left: 20px; }
.arena-text { overflow-wrap: anywhere; line-height: 1.6; }
.arena-answer { margin: 0; }
.arena-error { background: var(--ptw-error-bg); color: var(--ptw-error-text); border-color: var(--ptw-error-text); border-left-width: 4px; }
.arena-error h2, .arena-error p { color: var(--ptw-error-text); }
.arena-reveal { border-left: 4px solid var(--ptw-accent); }
.arena-note { color: var(--ptw-muted); font-size: 14px; margin: 6px 0; }
.arena-verdict { font-weight: 600; margin: 12px 0 0; }

/* the four vote buttons */
#votes { gap: 10px !important; flex-wrap: wrap; }
.arena-vote { min-height: 52px; border-radius: 12px !important; border: 1px solid var(--ptw-border-control) !important; background: var(--ptw-surface) !important; color: var(--ptw-text) !important; font-weight: 600; box-shadow: 0 2px 0 var(--ptw-border-soft); }
.arena-vote:hover { border-color: var(--ptw-accent) !important; color: var(--ptw-accent) !important; }

/* the score table: it scrolls inside its own box, and Gradio's dark default table borders are turned off */
.arena-table-wrap { overflow-x: auto; }
.arena-table { width: 100%; border-collapse: collapse; font-size: 15px; border: none !important; }
.arena-table tr { border: none !important; }
.arena-table th, .arena-table td { padding: 8px 10px; text-align: left; border-top: none !important; border-left: none !important; border-right: none !important; border-bottom: 1px solid var(--ptw-border-soft) !important; }
.arena-table thead th { color: var(--ptw-muted); font-size: 13px; text-transform: uppercase; letter-spacing: 0.05em; }

@media (max-width: 760px) {
  .arena-grid { grid-template-columns: minmax(0, 1fr); }
}
"""
````

`ui.py`:

````python
"""The page layout and the wiring between the controls. All text shown after a click comes from view.py."""
import random

import gradio as gr

from config import db_path
from groq_client import ask as groq_ask
from groq_client import list_models as groq_list_models
from handlers import make_handlers
from view import render_empty_html

HEADER_HTML = (
    '<header class="ptw-banner"><div>'
    '<h1 class="ptw-brand">AI Arena Clone</h1>'
    '<p class="ptw-tagline">Two real models answer. You vote. Then you see who wrote what.</p>'
    '</div><span class="ptw-badge">One fixed pair, your votes only</span></header>'
)

FOOTER_HTML = (
    '<footer class="ptw-footer">'
    "<p>Your prompt goes to Groq, once for each model. Your key is used for the request and is not saved.</p>"
    "<p>A model may name itself in its answer. When that happens the blind is weaker, and the page warns you.</p>"
    "</footer>"
)

VOTES = [("a", "A is better"), ("b", "B is better"), ("tie", "Tie"), ("both_bad", "Both bad")]


def build_app(ask=groq_ask, list_models=groq_list_models, db=None, rng=None, env=None) -> gr.Blocks:
    battle, vote = make_handlers(db or db_path(), ask, list_models, rng or random.Random(), env)

    with gr.Blocks(title="AI Arena Clone", analytics_enabled=False) as demo:
        gr.HTML(HEADER_HTML, padding=False)
        prompt = gr.Textbox(
            label="Your prompt",
            lines=3,
            max_lines=8,
            placeholder="Ask anything. Both models get exactly the same question.",
            elem_id="prompt",
        )
        with gr.Accordion("Use a different Groq key", open=False, elem_id="key-box"):
            api_key = gr.Textbox(label="Groq API key (optional)", type="password", placeholder="Leave empty to use GROQ_API_KEY from .env", elem_id="api-key")
        battle_button = gr.Button("Start battle", variant="primary", elem_id="battle")
        status = gr.HTML("", elem_id="status", padding=False)
        answers = gr.HTML(render_empty_html(), elem_id="answers", padding=False)
        battle_id = gr.State("")
        with gr.Row(visible=False, elem_id="votes") as votes:
            vote_buttons = {choice: gr.Button(label, elem_id=f"vote-{choice}", elem_classes=["arena-vote"]) for choice, label in VOTES}
        reveal = gr.HTML("", elem_id="reveal", padding=False)
        gr.HTML(FOOTER_HTML, padding=False)

        battle_button.click(battle, [prompt, api_key], [status, answers, votes, battle_id, reveal], api_name="battle", show_progress="hidden")
        for choice, button in vote_buttons.items():
            button.click(lambda bid, c=choice: vote(c, bid), battle_id, [status, votes, reveal], api_name=f"vote_{choice}", show_progress="hidden")
    return demo
````

`app.py`:

````python
"""Start AI Arena Clone: ../../.venv/bin/python app.py"""
from dotenv import load_dotenv

from arena_css import ARENA_CSS
from theme import CSS, HEAD, JS, build_theme
from ui import build_app


def launch_kwargs() -> dict:
    return {"theme": build_theme(), "css": CSS + ARENA_CSS, "head": HEAD, "js": JS, "footer_links": [], "show_error": False}


def main() -> None:
    load_dotenv()  # finds GROQ_API_KEY in the nearest .env above this folder
    build_app().launch(**launch_kwargs())


if __name__ == "__main__":
    main()
````

- [ ] **Step 4: Run the new tests, then the whole suite**

Run: `../../.venv/bin/python -m pytest -q tests/test_ui.py tests/test_app_e2e.py` and then `../../.venv/bin/python -m pytest -q`

Expected: PASS (19 passed), then PASS for the whole suite (122 passed).

No commit here. Plans and code are committed once, at the end, only when you say so.

### Task 9: Prove the tests can fail

The script breaks the code in 18 deliberate ways, one at a time, and checks that a test notices each one. It restores every file afterwards, even if interrupted.

**Files:**
- Create: `dev/mutate.py`

**Interfaces:**
- Consumes: the whole project.
- Produces: exit code 0 when every break is caught.

- [ ] **Step 1: Write the script**

`dev/mutate.py`:

````python
"""Break the code on purpose, one place at a time, and check that a test notices. Dev tool, not part of the app.

Run from the project folder:  ../../.venv/bin/python dev/mutate.py
Every line must start with CAUGHT. A line that starts with SURVIVED means a test is too weak: tighten it before trusting it.
The file is restored after each break, even if the run is interrupted.
"""
import os
import shutil
import subprocess
import sys

MUTATIONS = [
    ("reasoning text that never ends is kept", "clean.py", 'text = _OPEN.sub("", text)', "text = text", ["tests/test_clean.py"]),
    ("a maker name is never flagged", "leak.py", 'return bool(_NAMES.search(text or ""))', "return False", ["tests/test_leak.py"]),
    ("ties are counted as wins", "scoring.py", 'count[a]["ties"] += 1', 'count[a]["wins"] += 1', ["tests/test_scoring.py"]),
    ("the interval is too narrow", "scoring.py", "Z = 1.96", "Z = 1.0", ["tests/test_scoring.py"]),
    ("a second vote is allowed", "store.py", 'if row["status"] == "voted":', "if False:", ["tests/test_store.py"]),
    ("a vote on an unknown battle is allowed", "store.py", "if row is None:", "if False:", ["tests/test_store.py"]),
    ("a void battle can be voted on", "store.py", 'if row["status"] == "void":', "if False:", ["tests/test_store.py"]),
    ("the key is added to an error message", "groq_client.py", 'return AppError("Groq rejected the API key, check the key and try again")', 'return AppError(f"Groq rejected the API key, check the key and try again ({error})")', ["tests/test_groq_client.py"]),
    ("the position is never swapped", "arena.py", "if rng.random() < 0.5 else", "if False else", ["tests/test_arena.py"]),
    ("the saved order differs from the shown order", "arena.py", "Battle(battle_id, prompt, model_a, model_b, text_a, text_b)", "Battle(battle_id, prompt, PAIR[0], PAIR[1], text_a, text_b)", ["tests/test_arena.py"]),
    ("the models are asked one after the other", "arena.py", "max_workers=2", "max_workers=1", ["tests/test_arena.py"]),
    ("battles left uses the higher limit", "arena.py", "min(left) if left", "max(left) if left", ["tests/test_arena.py"]),
    ("the prompt length cap is gone", "arena.py", "if len(prompt) > MAX_PROMPT_CHARS:", "if False:", ["tests/test_arena.py"]),
    ("an answer is shown without escaping", "view.py", "return escape(value).replace", "return value.replace", ["tests/test_view.py"]),
    ("the key box is ignored", "handlers.py", 'key = (key_box or "").strip() or (env.get("GROQ_API_KEY") or "").strip()', 'key = (env.get("GROQ_API_KEY") or "").strip()', ["tests/test_handlers.py"]),
    ("a model name is shown before the vote", "handlers.py", "            render_notice_html(started),\n", '            render_notice_html(started) + LABELS["openai/gpt-oss-120b"],\n', ["tests/test_handlers.py", "tests/test_app_e2e.py"]),
    ("the text of a crash is logged", "handlers.py", 'log.error("unexpected %s in battle", type(e).__name__)', 'log.error("unexpected %s in battle", e)', ["tests/test_handlers.py"]),
    ("a raw colour outside the tokens", "arena_css.py", "#battle { min-height: 54px;", "#battle { color: #123456; min-height: 54px;", ["tests/test_ui.py"]),
]


def try_mutation(label, path, old, new, tests):
    text = open(path).read()
    if old not in text:
        return f"SKIPPED  {label}: the text to break was not found, update dev/mutate.py"
    shutil.copy2(path, path + ".bak")  # copy2 keeps the modified time, so Python sees the restored file as the original
    try:
        open(path, "w").write(text.replace(old, new, 1))
        # Do not write bytecode: a same-size break edited within one second would otherwise leave a stale compiled copy.
        result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-W", "ignore", "-p", "no:cacheprovider", *tests], capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    finally:
        shutil.move(path + ".bak", path)
    summary = result.stdout.strip().splitlines()[-1] if result.stdout.strip() else "no output"
    return f"{'CAUGHT  ' if result.returncode != 0 else 'SURVIVED'} {label}: {summary}"


if __name__ == "__main__":
    lines = [try_mutation(*m) for m in MUTATIONS]
    print("\n".join(lines))
    sys.exit(1 if any(not line.startswith("CAUGHT") for line in lines) else 0)
````

- [ ] **Step 2: Run it**

Run: `../../.venv/bin/python dev/mutate.py; echo "exit: $?"`

Expected: 18 lines, each starting with `CAUGHT`, then `exit: 0`. One of them ("the models are asked one after the other") takes about 5 seconds, because it waits for a call that never starts. If a line says `SURVIVED`, that test is too weak: tighten it before trusting the suite.

- [ ] **Step 3: Run the suite again**

Run: `../../.venv/bin/python -m pytest -q`

Expected: PASS (122 passed). The script left every file as it was.

### Task 10: Look at it in a real browser

A preview app with invented answers (for layout only, never for the README) and a click-through in headless Chrome. It checks what the unit tests cannot: that the vote buttons really appear and disappear, that no model name is on the page before the vote, that the page does not scroll sideways on a phone, and that keyboard focus is visible.

**Files:**
- Create: `dev/cdp.py` (copied from project 02), `dev/dev_fake.py`, `dev/preview.py`, `dev/browser_check.py`

**Interfaces:**
- Consumes: `build_app`, `launch_kwargs`.
- Produces: screenshots in `dev/shots/` (git-ignored) and a printed list of checks.

- [ ] **Step 1: Copy the Chrome driver and write the three dev files**

Run: `cp ../02-website-summarizer/dev/cdp.py dev/cdp.py`. It needs `websockets`, which is a dev tool only: `uv pip install --python ../../.venv/bin/python websockets Pillow` (do not add it to `requirements.txt`).

`dev/dev_fake.py`:

````python
"""Invented answers for testing dev tools. Not model output; never use anything recorded from these in the README."""
import time

from config import PAIR
from models import Answer

ANSWERS = {
    PAIR[0]: "A hash map stores values under keys.\n\nIt runs a hash function on the key to pick a bucket, so a lookup usually takes the same short time however many items are stored.\n\nTwo keys can land in one bucket. This is called a collision, and the map has a rule to handle it.",
    PAIR[1]: "A hash map is a table that finds a value from its key very quickly.\n\nIt turns the key into a number, uses the number as a position, and reads the value at that position.",
}


def fake_ask(model, prompt, api_key):
    time.sleep(1.5)
    return Answer(text=ANSWERS[model], requests_left=64 if model == PAIR[0] else 97)
````

`dev/preview.py`:

````python
"""Developer tool: the app with FAKE models, so the layout can be photographed and clicked. Not part of the app.

    ../../.venv/bin/python dev/preview.py 7871

The answers in dev/dev_fake.py are invented text for layout checks. They are not model output and must never go in the README.
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import launch_kwargs
from config import PAIR
from dev_fake import fake_ask
from ui import build_app

if __name__ == "__main__":
    port = int(sys.argv[1])
    demo = build_app(ask=fake_ask, list_models=lambda key: list(PAIR), db=Path(tempfile.mkdtemp()) / "preview.db", env={"GROQ_API_KEY": "preview-not-a-key"})
    demo.launch(server_port=port, **launch_kwargs())
````

`dev/browser_check.py`:

````python
"""Click through the real page in headless Chrome against the preview app (fake models). Dev tool, not part of the app.

    ../../.venv/bin/python dev/preview.py 7871 &        then:    ../../.venv/bin/python dev/browser_check.py 7871 [mobile]
Screenshots go to dev/shots/ (git-ignored). Run it from the project folder.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp  # noqa: E402

port = sys.argv[1]
mobile = len(sys.argv) > 2 and sys.argv[2] == "mobile"
width = 390 if mobile else 1280
tag = "phone" if mobile else "desktop"
os.makedirs("dev/shots", exist_ok=True)
b = cdp.Browser(port=9700 + int(port) % 100)
b.open(f"http://127.0.0.1:{port}", width=width, height=1000, mobile=mobile, wait=6)
NAMES = ["gpt-oss", "qwen", "alibaba", "openai"]


def set_value(selector, value):
    return b.js(f"""(() => {{ const el = document.querySelector({selector!r}); if (!el) return 'missing';
      const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
      Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, {value!r}); el.dispatchEvent(new Event('input', {{bubbles: true}})); return 'ok'; }})()""")


def visible(selector):
    return b.js(f"(() => {{ const e = document.querySelector({selector!r}); return !!e && e.offsetParent !== null; }})()")


def page_text():
    return b.js("document.body.innerText.toLowerCase()")


print("viewport:", b.js("window.innerWidth"), "| mobile:", mobile)
print("h1 count:", b.js("document.querySelectorAll('h1').length"))
print("vote buttons hidden at the start:", not visible("#vote-a"))
print("no model name on the page at the start:", not any(n in page_text() for n in NAMES))
print("prompt:", set_value("#prompt textarea", "Explain what a hash map is."))
b.js("document.querySelector('#battle').click()")
seen = []
for _ in range(20):
    time.sleep(0.4)
    text = b.js("document.querySelector('#status').innerText.replace(/\\s+/g,' ').slice(0,40)")
    if not seen or seen[-1] != text:
        seen.append(text)
print("status while waiting:", seen)
time.sleep(1.5)
print("two answers shown:", b.js("document.querySelectorAll('.arena-answer').length") == 2)
print("four vote buttons shown:", all(visible(f"#vote-{c}") for c in ("a", "b", "tie", "both_bad")))
print("vote button height:", b.js("Math.round(document.querySelector('#vote-a').getBoundingClientRect().height)"))
print("battles left shown:", "battles left today at your groq limit: 64" in page_text())
print("no model name before the vote:", not any(n in page_text() for n in NAMES))
print("no sideways scroll:", not b.js("document.documentElement.scrollWidth > document.documentElement.clientWidth"))
b.shot(f"dev/shots/arena-answers-{tag}.png")
b.js("document.querySelector('#vote-b').click()")
time.sleep(2)
print("vote buttons hidden after the vote:", not visible("#vote-a"))
text = page_text()
print("reveal names both models:", "gpt-oss-120b (openai)" in text and "qwen 3.8 27b (alibaba cloud)" in text)
print("score table shown:", b.js("document.querySelectorAll('.arena-table tbody tr').length") == 2)
print("verdict asks for more votes:", "too few votes to call a winner" in text)
print("no sideways scroll after the vote:", not b.js("document.documentElement.scrollWidth > document.documentElement.clientWidth"))
def press_tab():
    for kind in ("keyDown", "keyUp"):
        b.call("Input.dispatchKeyEvent", type=kind, key="Tab", code="Tab", windowsVirtualKeyCode=9)
    time.sleep(0.2)


b.js("document.querySelector('#prompt textarea').focus()")
reached = []
for _ in range(8):
    press_tab()
    reached.append(b.js("document.activeElement.id || document.activeElement.tagName"))
    if reached[-1] == "battle":
        break
print("Tab from the prompt reaches Start battle:", reached)
print("keyboard focus ring on Start battle:", b.js("getComputedStyle(document.activeElement).outlineWidth + ' ' + getComputedStyle(document.activeElement).outlineStyle"))
print("page background:", b.js("getComputedStyle(document.body).backgroundColor"))
b.shot(f"dev/shots/arena-reveal-{tag}.png")
b.close()
````

- [ ] **Step 2: Start the preview and run the check on a desktop window**

Run, in one terminal: `../../.venv/bin/python dev/preview.py 7871`

Run, in another: `../../.venv/bin/python dev/browser_check.py 7871`

Expected (this is the real output of this plan's replay; the waiting line can differ a little):

````text
viewport: 1280 | mobile: False
h1 count: 1
vote buttons hidden at the start: True
no model name on the page at the start: True
prompt: ok
status while waiting: ['In progress Asking both models. This tak', 'Battles left today at your Groq limit: 6']
two answers shown: True
four vote buttons shown: True
vote button height: 52
battles left shown: True
no model name before the vote: True
no sideways scroll: True
vote buttons hidden after the vote: True
reveal names both models: True
score table shown: True
verdict asks for more votes: True
no sideways scroll after the vote: True
Tab from the prompt reaches Start battle: ['BUTTON', 'battle']
keyboard focus ring on Start battle: 3px solid
page background: rgb(250, 246, 239)
````

No line may say `False`. The "Tab from the prompt" line lists the elements Tab passed through and ends with `battle`.

- [ ] **Step 3: Run it again as a phone (390 px wide)**

Run: `../../.venv/bin/python dev/browser_check.py 7871 mobile`

Expected, among the other lines:

````text
viewport: 390 | mobile: True
vote buttons hidden at the start: True
two answers shown: True
four vote buttons shown: True
vote button height: 52
no model name before the vote: True
no sideways scroll: True
vote buttons hidden after the vote: True
reveal names both models: True
score table shown: True
verdict asks for more votes: True
no sideways scroll after the vote: True
````

- [ ] **Step 4: Look at the screenshots**

Open `dev/shots/arena-answers-desktop.png`, `arena-reveal-desktop.png`, `arena-answers-phone.png` and `arena-reveal-phone.png`. Check by eye: the two answers sit side by side on a desktop and stacked on a phone, the reveal shows both model names, the score table has no dark lines around it, and nothing is cut off at the right edge. Stop the preview with Ctrl+C.

If a check fails, write a test that reproduces it first (in `tests/test_view.py` or `tests/test_ui.py`), watch it fail, then fix `view.py` or `arena_css.py`. Three problems were found this way while writing this plan: the score table made the phone page scroll sideways, Gradio drew dark lines on the table rows, and the verdict said "1 decisive votes". Their tests are already in the files above.

### Task 11: One real battle, the demo GIF, the README and the repository files

The only task that calls Groq. It uses about 2 requests for the real check and 2 more for the GIF. The owner reviews the results before anything is pushed.

**Files:**
- Create: `live_check.py`, `dev/make_demo_gif.py`, `docs/demo.gif`
- Replace: `README.md`
- Modify: `../../.gitignore`, `../../.env.example`, `../../README.md`

**Interfaces:**
- Consumes: the whole app and a real `GROQ_API_KEY` in `.env`.
- Produces: a verified real battle, the GIF and the documentation.

- [ ] **Step 1: Write the one-battle check**

`live_check.py`:

````python
"""One real battle against the two real models, to see with your own eyes that it works. Uses about 2 Groq requests.

Run it once, by hand:   ../../.venv/bin/python live_check.py
It reads GROQ_API_KEY from .env and never prints it. The battle goes into a temporary database, not your real one.
"""
import os
import tempfile
from pathlib import Path

from dotenv import load_dotenv

from arena import cast_vote, start_battle

load_dotenv()
key = os.environ.get("GROQ_API_KEY", "")
print("key loaded:", bool(key))

db = Path(tempfile.mkdtemp()) / "live_check.db"
started = start_battle("In two sentences, what is a hash map?", key, db)
print("answer A:", len(started.answer_a), "characters | answer B:", len(started.answer_b), "characters")
print("names itself:", started.leak_notice, "| cut at the cap:", started.truncated, "| battles left today:", started.battles_left)
print("--- Answer A ---")
print(started.answer_a)
print("--- Answer B ---")
print(started.answer_b)

reveal = cast_vote(started.battle_id, "tie", db)
print("Answer A was:", reveal.label_a, "| Answer B was:", reveal.label_b)
````

- [ ] **Step 2: Run one real battle**

Run: `../../.venv/bin/python live_check.py`

Expected shape (the words of the answers are the models' own and will differ every time):

````text
key loaded: True
answer A: <number> characters | answer B: <number> characters
names itself: False | cut at the cap: False | battles left today: <a number under 100>
--- Answer A ---
<a clear answer to the question>
--- Answer B ---
<a clear answer to the question>
Answer A was: <one of the two model labels> | Answer B was: <the other label>
````

Read both answers yourself. Check: both are real answers with no reasoning text, no `<think>` and no empty reply; the two labels are different; `battles left today` is a number. If an answer names its maker, `names itself` is `True` and that is correct behaviour, not a failure. Do not run this more than once or twice: each run uses 2 of your Groq requests.

- [ ] **Step 3: Write the GIF recorder and test it with fake models**

`dev/make_demo_gif.py`:

````python
"""Record docs/demo.gif by driving the REAL app in headless Chrome, with a REAL battle. Dev tool, not part of the app.

    ../../.venv/bin/python dev/make_demo_gif.py            real models: uses about 2 Groq requests, needs GROQ_API_KEY in .env
    ../../.venv/bin/python dev/make_demo_gif.py --fake X   fake models, writes to X: only for testing this script

The battle goes into a temporary database. The key is in .env, never typed on screen, and the key box stays closed.
"""
import base64
import io
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import cdp  # noqa: E402
from app import launch_kwargs  # noqa: E402
from ui import build_app  # noqa: E402

FAKE = "--fake" in sys.argv
OUT = sys.argv[sys.argv.index("--fake") + 1] if FAKE else os.path.join(ROOT, "docs", "demo.gif")
WIDTH, HEIGHT, OUT_WIDTH = 1100, 1000, 960
PROMPT = "Explain what a hash map is, in three sentences."
FONT = next((p for p in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf") if os.path.exists(p)), None)

os.environ["ARENA_DB"] = str(Path(tempfile.mkdtemp()) / "demo.db")
if FAKE:
    from dev_fake import fake_ask  # noqa: E402
    from config import PAIR  # noqa: E402

    demo = build_app(ask=fake_ask, list_models=lambda key: list(PAIR), env={"GROQ_API_KEY": "not-a-key"})
else:
    from dotenv import load_dotenv  # noqa: E402

    load_dotenv()
    demo = build_app()
_, url, _ = demo.launch(prevent_thread_lock=True, quiet=True, **launch_kwargs())
b = cdp.Browser(port=9811)
b.open(url, width=WIDTH, height=HEIGHT, wait=6)
frames: list[tuple[Image.Image, int]] = []


def caption(image, text):
    bar = 64
    canvas = Image.new("RGB", (image.width, image.height + bar), "#2a2520")
    canvas.paste(image, (0, 0))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(FONT, 28) if FONT else ImageFont.load_default()
    box = draw.textbbox((0, 0), text, font=font)
    draw.text(((canvas.width - (box[2] - box[0])) / 2, image.height + (bar - (box[3] - box[1])) / 2 - 4), text, fill="#fffdf9", font=font)
    return canvas


def snap(text, seconds):
    data = b.call("Page.captureScreenshot", format="png")["data"]  # the window as it is now, including its scroll position
    image = Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")
    frames.append((caption(image.resize((OUT_WIDTH, round(HEIGHT * OUT_WIDTH / WIDTH)), Image.LANCZOS), text), int(seconds * 1000)))


def ring(selector):
    b.js(f"(() => {{ const e = document.querySelector({selector!r}); e.style.outline = '4px solid #2a2520'; e.style.outlineOffset = '3px'; }})()")


def click(selector):
    b.js(f"(() => {{ const e = document.querySelector({selector!r}); e.style.outline = ''; e.click(); }})()")


def wait_for(expression, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if b.js(expression):
            return
        time.sleep(0.5)
    raise SystemExit(f"timed out waiting for: {expression}")


try:
    snap("AI Arena Clone: two real models, one blind vote", 2.2)
    b.js(f"""(() => {{ const el = document.querySelector('#prompt textarea');
      Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(el, {PROMPT!r}); el.dispatchEvent(new Event('input', {{bubbles: true}})); }})()""")
    time.sleep(0.5)
    snap("1. Type a prompt", 1.6)
    ring("#battle")
    snap("2. Start the battle", 1.0)
    click("#battle")
    time.sleep(0.8)
    snap("Both models answer the same question", 1.4)
    wait_for("document.querySelectorAll('.arena-answer').length === 2", 90)
    time.sleep(0.5)
    snap("3. Two answers, and you do not know who wrote which", 4.0)
    ring("#vote-a")
    snap("4. Vote for the better answer (a demo vote)", 1.4)
    click("#vote-a")
    wait_for("document.querySelectorAll('.arena-table tbody tr').length === 2", 20)
    time.sleep(0.5)
    b.js("window.scrollTo(0, document.documentElement.scrollHeight)")  # the result is taller than the window: show its bottom
    time.sleep(0.4)
    snap("5. Now you see who wrote what, and the score so far", 4.5)
finally:
    b.close()
    demo.close()

images = [f.convert("P", palette=Image.ADAPTIVE, colors=96) for f, _ in frames]
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
images[0].save(OUT, save_all=True, append_images=images[1:], duration=[d for _, d in frames], loop=0, optimize=True, disposal=2)
print(f"saved {OUT}: {len(frames)} frames, {os.path.getsize(OUT) / 1024 / 1024:.2f} MB, {images[0].width}x{images[0].height}")
````

Run: `../../.venv/bin/python dev/make_demo_gif.py --fake dev/shots/fake_check.gif`

Expected: a line like `saved <the path you gave>: 7 frames, 0.51 MB, 960x937`. Open the file and look at it. This only tests the recorder. Never use a recording made with fake models in the README.

- [ ] **Step 4: Record the real GIF**

Run: `../../.venv/bin/python dev/make_demo_gif.py`

Expected: `saved .../docs/demo.gif: 7 frames, <under 3> MB, 960x937`. It runs one real battle in a temporary database (about 2 requests) and takes up to a minute and a half. Open `docs/demo.gif` and check every frame: the key is not visible anywhere (the key box is closed and empty), no model name is on screen before the vote, the answers are real, and the last frame shows the reveal and the score table.

- [ ] **Step 5: Repository files**

Add these lines at the end of `../../.gitignore`:

````text
*.db
*.db-wal
*.db-shm
````

Replace `../../.env.example` with:

````text
# Create your own free key at console.groq.com (API Keys). Keys are never stored in this repository.
GROQ_API_KEY=your-groq-key-here
OPENAI_API_KEY=your-openai-key-here
````

In `../../README.md`, replace the row for project 03 with:

````text
| 03 | [AI Arena Clone](projects/03-arena-clone) | Two real models answer one prompt, you vote without knowing who wrote what, then see the score | Gradio, Groq (gpt-oss-120b and Qwen 3.8 27B), SQLite | Built, not deployed yet |
````

- [ ] **Step 6: The project README**

Replace `README.md` in the project folder with this. Run `python -m pytest -q` first and make the test count match what it prints.

````markdown
# AI Arena Clone

Send one prompt to two real models, read both answers without knowing which model wrote which, vote for the better one, then see who wrote what and the score so far.

![AI Arena Clone demo](docs/demo.gif)

The demo was recorded from a real battle between the two real models.

## Why blind

A model's name changes how people judge its answer. Hiding the names makes the vote about the answer. Arena-style sites do this with many models and many voters. This is a small personal version: one fixed pair of models and one voter, you.

## What it does

- You type a prompt. The app sends the same prompt to `openai/gpt-oss-120b` and `qwen/qwen3.8-27b` through Groq's free API, at the same time.
- Which model is shown as Answer A is random for every battle, and the choice is saved.
- You vote: A is better, B is better, Tie or Both bad. Then the page reveals which model wrote which answer.
- The score is each model's win rate with a 95 percent interval. Ties and "Both bad" do not change the win rate. Until there are 20 decisive votes the page says "Too few votes to call a winner".

## Set up (you must generate your own Groq key)

The key is not in this repository, and it never will be. To run the app you create your own:

1. Make a free account at console.groq.com and create a key under API Keys.
2. In the repository root, copy `.env.example` to `.env` and put your key after `GROQ_API_KEY=`. The file `.env` is git-ignored.
3. Install the packages: `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
4. Start the app: `cd projects/03-arena-clone && python app.py`, then open the address it prints.

A key pasted into the "Use a different Groq key" box overrides `.env` for that battle. It is never saved or logged.

## Rules that keep the vote honest

- No model name is on the page before you vote. The scoreboard appears only after a vote.
- The server keeps each battle. Your vote sends only the battle id and your choice, and the server decides which model that choice means.
- A battle can be voted on once. A battle where a model failed counts for nothing.
- Both models get the same prompt, the same short system prompt (it asks them not to name their maker) and the same 700 token answer cap. Reasoning text is switched off for each model and stripped from the answer if it appears.

## Limits

- The blind can leak. A model can name itself in its answer, or be recognised by its style. The system prompt asks both not to name themselves, and the page warns you when an answer names its maker. Style cannot be hidden: in the real runs I checked, gpt-oss wrote some hyphens as a special non-breaking character and Qwen did not.
- One voter means the score shows your taste, not a general ranking. With few votes the interval is wide.
- Groq's free limits are per model. On the account used to build this (checked 2026-12-23) each model allowed 100 requests a day and 8,000 tokens a minute. A battle uses one request on each model, so about 100 battles a day. Your account may differ. The page shows the battles left today, read from Groq's response headers.
- The pair is fixed in `config.py`. If Groq removes a model, the app tells you which one is missing.
- Single-turn prompts only, up to 2000 characters. Prompts, answers and votes are saved in a local `arena.db` file, which is git-ignored.
- The visual and click-through checks used Google Chrome only.

## Tests

```bash
cd projects/03-arena-clone
python -m pytest
```

122 tests pass. They never call Groq: the model calls are replaced by fakes, and the app is also tested end to end through its real web interface. `dev/mutate.py` breaks the code in 18 deliberate ways, for example letting a second vote through or showing a model name before the vote, and a test catches every break. `live_check.py` runs one real battle by hand, and `dev/make_demo_gif.py` records the GIF above from the running app.

The design and the build plan are in `../../docs/superpowers/`.
````

- [ ] **Step 7: Final checks, then stop**

Run: `../../.venv/bin/python -m pytest -q`, `../../.venv/bin/python dev/mutate.py` and `git -C ../.. status --short`.

Expected: all tests pass (122 passed), 18 lines starting with `CAUGHT`, and a status that shows no `.env`, no `.db` file, no `dev/shots` and no `tests/fixtures`.

Then stop. Show the owner the real check output, the GIF and the README. Commit and push only when the owner says so: stage explicit paths, write the message in the owner's name only, and push straight to `origin main`.

---

## Self-review

- Spec coverage: blind battle (Tasks 5, 7, 8), random saved position (5), parallel calls (5), cleaning (1), shared prompt and caps (4), vote once and server-side mapping (3, 5), void battles (5), head-to-head scoring with intervals (2), reveal and scoreboard only after the vote (6, 7), leak warning (1, 6), battles left from headers (4, 5), key handling (4, 7), the real check, GIF and README (11).
- Placeholders: none. Every code step holds the code that was run. The only angle-bracket text is in the expected output of the real Groq run, where the words come from the models.
- Names match across tasks: `start_battle`, `cast_vote`, `Started`, `Reveal`, `make_handlers`, `build_app`, `standings`, `verdict`, `record_vote`, `ask`, `list_models`.