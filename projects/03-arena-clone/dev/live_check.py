"""One real battle against the two real models, to see with your own eyes that it works. Uses about 2 Groq requests.

Run it once, by hand:   ../../.venv/bin/python dev/live_check.py
It reads GROQ_API_KEY from .env and never prints it. The battle goes into a temporary database, not your real one.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the project folder, for the arena_clone package

import os
import tempfile
from pathlib import Path

from dotenv import load_dotenv

from arena_clone.battle.arena import cast_vote, start_battle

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
