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
    ("key shown to the user after a crash", "summarizer/screen/handlers.py", 'outcome["crash"] = True', 'outcome["error"] = str(e)', ["tests/test_handlers.py"]),
    ("key written to the log after a crash", "summarizer/screen/handlers.py", 'log.error("unexpected %s in generate", type(e).__name__)', 'log.error("unexpected %s in generate with key %s", type(e).__name__, api_key)', ["tests/test_handlers.py"]),
    ("handler passes a keyword the real engine does not have", "summarizer/screen/handlers.py", "                provider=provider,\n", "                provider_name=provider,\n", ["tests/test_handlers.py"]),
    ("download enabled while working", "summarizer/screen/handlers.py", 'yield render_progress_html(step, source_kind), _download(None), ""', 'yield render_progress_html(step, source_kind), gr.update(interactive=True), ""', ["tests/test_handlers.py"]),
    ("missing key still calls the engine", "summarizer/screen/handlers.py", '        yield _error(f"Enter your {label} API key first.", source_kind)\n        return\n', "        pass\n", ["tests/test_handlers.py"]),
    ("theme: no dark overrides", "summarizer/screen/theme.py", 'settings = {**colours, **{f"{name}_dark": value for name, value in colours.items()}}', "settings = {**colours}", ["tests/test_theme.py"]),
    ("theme: no keyboard focus rule", "summarizer/screen/theme.py", ":focus-visible, #roles label:focus-within", ".never-matches, #roles label:focus-within", ["tests/test_theme.py"]),
    ("theme: a raw colour outside the tokens", "summarizer/screen/theme.py", "#generate { min-height: 54px;", "#generate { color: #123456; min-height: 52px;", ["tests/test_theme.py"]),
    ("ui: key box is not a password field", "summarizer/screen/ui.py", 'type="password",', 'type="text",', ["tests/test_ui.py"]),
    ("theme: placeholder colour removed", "summarizer/screen/theme.py", "::placeholder { color: var(--ptw-muted); opacity: 1; }", "", ["tests/test_theme.py"]),
    ("ui: the brand is not a heading", "summarizer/screen/ui.py", '<h1 class="ptw-brand">AI Cited Summarizer</h1>', '<div class="ptw-brand">AI Cited Summarizer</div>', ["tests/test_ui.py"]),
    ("ui: analytics on", "summarizer/screen/ui.py", "analytics_enabled=False", "analytics_enabled=True", ["tests/test_ui.py"]),
    ("view: result text not escaped", "summarizer/screen/view.py", "<li>{escape(item.text)} <sup>", "<li>{item.text} <sup>", ["tests/test_view.py"]),
    ("view: evidence quote not escaped", "summarizer/screen/view.py", "<q>{escape(quote)}</q>", "<q>{quote}</q>", ["tests/test_view.py"]),
    ("view: error message not escaped", "summarizer/screen/view.py", "<p>{escape(_sentence(message))}</p>", "<p>{_sentence(message)}</p>", ["tests/test_view.py"]),
    ("tokens: muted text too pale", "summarizer/screen/tokens.py", '"muted": "#6b6050"', '"muted": "#a09585"', ["tests/test_tokens.py"]),
    ("tokens: control border too faint", "summarizer/screen/tokens.py", '"border_control": "#8a7e6c"', '"border_control": "#e0d4bf"', ["tests/test_tokens.py"]),
    ("engine: checking step never reported", "summarizer/answering/engine.py", '    notify("checking")\n', "", ["tests/test_engine.py"]),
    ("engine: style ignored", "summarizer/answering/presets.py", 'instruction = STYLES[style] if preset.id == "general" and style else spec.instruction', "instruction = spec.instruction", ["tests/test_presets.py", "tests/test_engine.py"]),
]


def try_mutation(label, path, old, new, tests):
    text = open(path).read()
    if old not in text:
        return f"SKIPPED  {label}: the text to break was not found, update dev/mutate.py"
    shutil.copy2(path, path + ".bak")  # copy2 keeps the modified time, so Python sees the restored file as the original
    try:
        open(path, "w").write(text.replace(old, new, 1))
        # Do not write bytecode: a broken value of the same length as the original, edited within one second, would otherwise
        # leave a stale compiled copy behind that Python trusts (it checks only the size and the modified time).
        result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-W", "ignore", "-p", "no:cacheprovider", *tests], capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    finally:
        shutil.move(path + ".bak", path)
    summary = result.stdout.strip().splitlines()[-1] if result.stdout.strip() else "no output"
    return f"{'CAUGHT  ' if result.returncode != 0 else 'SURVIVED'} {label}: {summary}"


if __name__ == "__main__":
    lines = [try_mutation(*m) for m in MUTATIONS]
    print("\n".join(lines))
    sys.exit(1 if any(not line.startswith("CAUGHT") for line in lines) else 0)
