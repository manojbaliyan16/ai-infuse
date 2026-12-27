"""Start the real app in this process, call it the way a browser does, and check what comes back."""
import json
from pathlib import Path

import pytest
from gradio_client import Client

from app import launch_kwargs
from summarizer.models import AppError, Item, Result, Section
from summarizer.screen.ui import build_app

KEY = "sk-secret-123"


def sample_result():
    return Result(
        role="General",
        source="example.com",
        title="Sample Page",
        sections=[Section("Summary", "grounded", [Item("Fact A", "quote a quote a")])],
        confirmed=1,
        total=1,
        truncated=False,
    )


@pytest.fixture
def start():
    servers = []

    def _start(run):
        demo = build_app(run=run)
        _, url, _ = demo.launch(prevent_thread_lock=True, quiet=True, **launch_kwargs())
        servers.append(demo)
        return demo, Client(url, verbose=False)

    yield _start
    for demo in servers:
        demo.close()


def ok_run(**kwargs):
    for step in ("fetching", "asking", "checking"):
        kwargs["on_step"](step)
    return sample_result()


def call(client, key=KEY, source="example.com", tone="professional"):
    return client.predict("general", "short", tone, "groq", key, "", source, api_name="/generate")


def test_a_request_returns_the_two_column_result_and_a_download_file(start):
    _, client = start(ok_run)
    html, download, markdown = call(client)
    assert 'class="ptw-result"' in html and 'class="ptw-evidence"' in html and "1 of 1 claims confirmed" in html
    assert Path(download["value"]).read_text(encoding="utf-8") == markdown
    assert markdown.startswith("# Sample Page")


def test_an_engine_error_comes_back_as_an_alert_with_a_hint(start):
    def blocked(**kwargs):
        raise AppError("the site returned status 403 (the site blocks automated access)")

    _, client = start(blocked)
    html, download, markdown = call(client)
    assert 'role="alert"' in html and "paste the article text" in html and markdown == ""


def test_a_missing_key_is_caught_before_the_engine_runs(start):
    def must_not_run(**kwargs):
        raise AssertionError("engine was called")

    _, client = start(must_not_run)
    html, _, _ = call(client, key="")
    assert "Enter your Groq API key" in html


def test_the_key_is_never_in_the_page_config_the_logs_or_the_answer(start, capfd):
    demo, client = start(ok_run)
    html, download, markdown = call(client)
    logs = capfd.readouterr()
    assert KEY not in html and KEY not in markdown and KEY not in json.dumps(demo.get_config_file(), default=str)
    assert KEY not in logs.out and KEY not in logs.err
    assert KEY not in Path(download["value"]).read_text(encoding="utf-8")


def test_launch_settings_turn_off_the_api_footer_and_apply_the_studio_theme():
    settings = launch_kwargs()
    assert settings["footer_links"] == [] and settings["show_error"] is False
    assert {"theme", "css", "head", "js"} <= set(settings)
