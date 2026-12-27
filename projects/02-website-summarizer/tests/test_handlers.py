import functools
import json
from pathlib import Path

import pytest

from summarizer.answering import engine
from summarizer.screen.handlers import generate, split_source, write_markdown
from summarizer.answering.samples import SAMPLES
from summarizer.models import AppError, Item, Page, Result, Section
from summarizer.screen.render import result_to_markdown


KEY = "sk-secret-123"


def make_result(title="Sample Page"):
    return Result(
        role="General",
        source="example.com",
        title=title,
        sections=[Section("Summary", "grounded", [Item("Fact A", "quote a quote a")])],
        confirmed=1,
        total=1,
        truncated=False,
    )


class FakeRun:
    """Stands in for engine.run. Reports the steps like the real one and records the arguments."""

    def __init__(self, result=None, error=None, steps=("fetching", "asking", "checking")):
        self.result, self.error, self.steps, self.calls = result or make_result(), error, steps, []

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        for step in self.steps:
            kwargs["on_step"](step)
        if self.error is not None:
            raise self.error
        return self.result


def ask(fake, **overrides):
    args = dict(role="general", style="short", tone="professional", provider="groq", api_key=KEY, model="", source="example.com")
    args.update(overrides)
    return list(generate(*[args[k] for k in ("role", "style", "tone", "provider", "api_key", "model", "source")], run=fake))


def test_write_markdown_saves_the_rendered_result():
    path = Path(write_markdown(make_result()))
    assert path.read_text(encoding="utf-8") == result_to_markdown(make_result())
    assert path.suffix == ".md"


def test_write_markdown_uses_a_safe_file_name_whatever_the_title_says():
    path = Path(write_markdown(make_result(title="../../etc/passwd <script> & more")))
    assert path.parent.name != ".." and "/" not in path.name and ".." not in path.name
    assert path.name.startswith("ai-cited-summarizer-") and path.exists()


def test_a_missing_key_shows_an_error_and_never_calls_the_engine():
    fake = FakeRun()
    out = ask(fake, api_key="   ")
    assert len(out) == 1 and "Enter your Groq API key" in out[0][0] and 'role="alert"' in out[0][0]
    assert fake.calls == []


def test_an_empty_box_is_explained():
    fake = FakeRun()
    assert "Enter a page link or paste the article text" in ask(fake, source="   ")[0][0]
    assert fake.calls == []


def test_a_link_without_https_is_treated_as_a_link_and_an_article_as_text():
    assert split_source("example.com/article") == ("link", "example.com/article", "")
    assert split_source("  https://example.com/a?b=1  ") == ("link", "https://example.com/a?b=1", "")
    assert split_source("www.bbc.com/news") == ("link", "www.bbc.com/news", "")
    assert split_source("Python was first released in 1991.") == ("paste", "", "Python was first released in 1991.")
    assert split_source("one.two three") == ("paste", "", "one.two three")  # a space means it is text, not a link
    assert split_source("line one\nline two.com")[0] == "paste"


def test_progress_is_streamed_and_then_the_result():
    out = ask(FakeRun())
    assert len(out) == 4  # three progress screens, then the result
    assert "Working" in out[0][0] and "Fetching the page" in out[0][0]
    assert "claims confirmed" in out[-1][0]
    assert out[-1][2] == result_to_markdown(make_result())
    assert Path(out[-1][1]["value"]).exists() and out[-1][1]["interactive"] is True


def test_the_download_is_disabled_while_working():
    out = ask(FakeRun())
    assert out[0][1]["interactive"] is False


def test_link_mode_sends_the_url_and_paste_mode_sends_the_text():
    fake = FakeRun(steps=("asking", "checking"))
    ask(fake, source="example.com")
    ask(fake, source="some page text")
    assert (fake.calls[0]["url"], fake.calls[0]["text"]) == ("example.com", None)
    assert (fake.calls[1]["url"], fake.calls[1]["text"]) == (None, "some page text")


def test_paste_mode_does_not_show_a_fetching_step():
    out = ask(FakeRun(steps=("asking", "checking")), source="some page text")
    assert all("Fetching" not in html for html, _, _ in out)


def test_style_is_sent_for_the_general_role_only_and_blank_model_becomes_none():
    fake = FakeRun()
    ask(fake, role="general", style="bullets", model="")
    ask(fake, role="teacher", style="bullets", model="  my-model ")
    assert fake.calls[0]["style"] == "bullets" and fake.calls[0]["model"] is None
    assert fake.calls[1]["style"] is None and fake.calls[1]["model"] == "my-model"


def test_an_engine_error_becomes_an_error_panel_with_a_hint():
    err = AppError("the site returned status 403 (the site blocks automated access)")
    out = ask(FakeRun(error=err, steps=("fetching",)))
    html = out[-1][0]
    assert 'role="alert"' in html and "status 403" in html and "paste the article text" in html
    assert out[-1][1]["interactive"] is False


def test_an_unexpected_crash_shows_a_generic_message_and_never_the_key():
    out = ask(FakeRun(error=ValueError(f"boom {KEY}"), steps=()))
    html = out[-1][0]
    assert "Something went wrong" in html and KEY not in html and "boom" not in html


def test_an_unexpected_crash_logs_only_the_exception_type(caplog):
    with caplog.at_level("ERROR", logger="ai_cited_summarizer"):
        ask(FakeRun(error=ValueError(f"boom {KEY}"), steps=()))
    assert "ValueError" in caplog.text
    assert KEY not in caplog.text and "boom" not in caplog.text


def test_the_key_never_appears_in_anything_that_is_shown():
    out = ask(FakeRun())
    assert all(KEY not in html and KEY not in md for html, _, md in out)


def test_the_handler_and_the_real_engine_agree_on_every_argument():
    """FakeRun accepts any keyword, so only the real engine.run can catch a renamed or dropped argument."""
    text = "Python was first released on 20 February 1991 by Guido van Rossum."
    answer = json.dumps({"sections": [{"heading": "Summary", "items": [{"text": "Released in 1991", "quote": "first released on 20 February 1991", "facts": []}]}]})
    real_engine = functools.partial(
        engine.run,
        fetch=lambda url: Page(title="Sample Page", text=text, truncated=False),
        generator=lambda provider, api_key, system, user, model=None: answer,
    )
    out = ask(real_engine, style="bullets")
    assert "Working</span> Fetching the page" in out[0][0]  # the real engine's first step reaches the screen
    assert "1 of 1 claims confirmed" in out[-1][0] and "Released in 1991" in out[-1][0]


def test_the_chosen_personality_is_sent_to_the_engine():
    fake = FakeRun()
    ask(fake, tone="snarky")
    assert fake.calls[0]["tone"] == "snarky"


def test_a_sample_page_with_no_key_shows_a_saved_example_and_never_calls_the_engine():
    fake = FakeRun()
    sample = SAMPLES["startup"]
    out = ask(fake, api_key="", source=sample.text, tone="friendly")
    assert fake.calls == [] and len(out) == 1
    html, download, markdown = out[0]
    assert "Example result" in html and "no model was used" in html
    assert "claims confirmed" in html and 'class="ptw-evidence"' in html
    assert download["interactive"] is True and markdown.startswith("# ")


def test_the_example_changes_with_the_personality():
    sample = SAMPLES["news"]
    friendly = ask(FakeRun(), api_key="", source=sample.text, tone="friendly")[0][0]
    snarky = ask(FakeRun(), api_key="", source=sample.text, tone="snarky")[0][0]
    assert friendly != snarky


def test_a_sample_page_with_a_key_uses_the_real_engine():
    fake = FakeRun(steps=("asking", "checking"))
    ask(fake, api_key=KEY, source=SAMPLES["blog"].text)
    assert len(fake.calls) == 1 and fake.calls[0]["text"] == SAMPLES["blog"].text


def test_your_own_text_with_no_key_still_asks_for_the_key():
    fake = FakeRun()
    out = ask(fake, api_key="", source="Some other article text that is not one of the samples.")
    assert "Enter your Groq API key" in out[0][0] and fake.calls == []
