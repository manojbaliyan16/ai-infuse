"""The SQLite file. Every call opens its own connection, because Gradio runs handlers on different threads."""
import datetime
import sqlite3
from contextlib import closing

from arena_clone.models import AppError, Battle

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
