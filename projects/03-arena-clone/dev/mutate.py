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
    ("reasoning text that never ends is kept", "arena_clone/battle/clean.py", 'text = _OPEN.sub("", text)', "text = text", ["tests/test_clean.py"]),
    ("a maker name is never flagged", "arena_clone/battle/leak.py", 'return bool(_NAMES.search(text or ""))', "return False", ["tests/test_leak.py"]),
    ("ties are counted as wins", "arena_clone/battle/scoring.py", 'count[a]["ties"] += 1', 'count[a]["wins"] += 1', ["tests/test_scoring.py"]),
    ("the interval is too narrow", "arena_clone/battle/scoring.py", "Z = 1.96", "Z = 1.0", ["tests/test_scoring.py"]),
    ("a second vote is allowed", "arena_clone/battle/store.py", 'if row["status"] == "voted":', "if False:", ["tests/test_store.py"]),
    ("a vote on an unknown battle is allowed", "arena_clone/battle/store.py", "if row is None:", "if False:", ["tests/test_store.py"]),
    ("a void battle can be voted on", "arena_clone/battle/store.py", 'if row["status"] == "void":', "if False:", ["tests/test_store.py"]),
    ("the key is added to an error message", "arena_clone/battle/groq_client.py", 'return AppError("Groq rejected the API key, check the key and try again")', 'return AppError(f"Groq rejected the API key, check the key and try again ({error})")', ["tests/test_groq_client.py"]),
    ("the position is never swapped", "arena_clone/battle/arena.py", "if rng.random() < 0.5 else", "if False else", ["tests/test_arena.py"]),
    ("the saved order differs from the shown order", "arena_clone/battle/arena.py", "Battle(battle_id, prompt, model_a, model_b, text_a, text_b)", "Battle(battle_id, prompt, PAIR[0], PAIR[1], text_a, text_b)", ["tests/test_arena.py"]),
    ("the models are asked one after the other", "arena_clone/battle/arena.py", "max_workers=2", "max_workers=1", ["tests/test_arena.py"]),
    ("battles left uses the higher limit", "arena_clone/battle/arena.py", "min(left) if left", "max(left) if left", ["tests/test_arena.py"]),
    ("the prompt length cap is gone", "arena_clone/battle/arena.py", "if len(prompt) > MAX_PROMPT_CHARS:", "if False:", ["tests/test_arena.py"]),
    ("an answer is shown without escaping", "arena_clone/screen/view.py", "return escape(value).replace", "return value.replace", ["tests/test_view.py"]),
    ("the key box is ignored", "arena_clone/screen/handlers.py", 'key = (key_box or "").strip() or (env.get("GROQ_API_KEY") or "").strip()', 'key = (env.get("GROQ_API_KEY") or "").strip()', ["tests/test_handlers.py"]),
    ("a model name is shown before the vote", "arena_clone/screen/handlers.py", "            render_notice_html(started),\n", '            render_notice_html(started) + LABELS["openai/gpt-oss-120b"],\n', ["tests/test_handlers.py", "tests/test_app_e2e.py"]),
    ("the text of a crash is logged", "arena_clone/screen/handlers.py", 'log.error("unexpected %s in battle", type(e).__name__)', 'log.error("unexpected %s in battle", e)', ["tests/test_handlers.py"]),
    ("a raw colour outside the tokens", "arena_clone/screen/arena_css.py", "#battle { min-height: 54px;", "#battle { color: #123456; min-height: 54px;", ["tests/test_ui.py"]),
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
