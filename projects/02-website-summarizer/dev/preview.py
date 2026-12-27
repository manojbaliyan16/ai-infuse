"""Developer tool: show one screen state with SAMPLE data, so it can be photographed. Not part of the app.

    ../../.venv/bin/python dev/preview.py result 7871     (states: empty, progress, result, error, live)

The sample text below is invented for layout checks. It is not model output and must never appear in the README as a real result.
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from summarizer.models import Item, Result, Section
from app import launch_kwargs
from summarizer.answering.samples import demo_result
from summarizer.screen.ui import build_app
from summarizer.screen.view import render_empty_html, render_error_html, render_progress_html, render_result_html

SAMPLE = Result(
    role="Teacher",
    source="example.com/article",
    title="Sample page title for a layout check",
    sections=[
        Section("Key points", "grounded", [
            Item("A first sample key point, written in plain sentences.", "an exact quote that supports the first sample point"),
            Item("A second sample key point with a figure of 20 in it.", "a second exact quote that mentions the figure 20"),
            Item("A third sample point.", "the third supporting quote from the page"),
        ]),
        Section("Vocabulary", "grounded", [Item("Sample term: a short meaning taken from the page.", "sample term is described here on the page")]),
        Section("Discussion questions", "drafted", [
            Item("Why might this sample matter to a class?", facts=["an exact quote that supports the first sample point"], flagged=False),
            Item("What would you check before relying on it?", facts=["a quote that was not confirmed"], flagged=True),
        ]),
    ],
    confirmed=4,
    total=6,
    truncated=True,
)

STATES = {
    "empty": render_empty_html(),
    "progress": render_progress_html("asking"),
    "result": render_result_html(SAMPLE),
    "demo": render_result_html(demo_result("news", "friendly")),
    "error": render_error_html("the site returned status 403 (the site blocks automated access)", "Open the page in your browser, copy its text, and paste the article text into the box instead."),
}

def slow_fake_run(**kwargs):
    """Pretends to be the engine, with pauses so the progress screens can be seen. Returns the SAMPLE result."""
    for step in ("fetching", "asking", "checking"):
        if step == "fetching" and not kwargs.get("url"):
            continue
        kwargs["on_step"](step)
        time.sleep(1.2)
    return SAMPLE


if __name__ == "__main__":
    state, port = sys.argv[1], int(sys.argv[2])
    app = build_app(run=slow_fake_run) if state == "live" else build_app(initial_html=STATES[state])
    app.launch(server_port=port, **launch_kwargs())
