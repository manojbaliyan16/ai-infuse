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
    return Path(os.environ.get("ARENA_DB") or Path(__file__).resolve().parents[1] / "arena.db")
