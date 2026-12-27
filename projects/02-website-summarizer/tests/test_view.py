import re

from summarizer.models import Item, Result, Section
from summarizer.screen.view import (
    error_hint,
    provider_note_html,
    render_empty_html,
    render_error_html,
    render_progress_html,
    render_result_html,
    render_role_hint_html,
)


def make_result(truncated=False, total=4):
    return Result(
        role="Teacher",
        source="example.com",
        title="Sample Page",
        sections=[
            Section("Key points", "grounded", [Item("Fact A", "quote a quote a"), Item("Fact B", "quote b quote b")]),
            Section("Discussion questions", "drafted", [Item("Why?", facts=["x"], flagged=True), Item("How?")]),
        ],
        confirmed=2,
        total=total,
        truncated=truncated,
    )


def test_result_has_a_numbered_reference_for_every_grounded_item():
    html = render_result_html(make_result())
    assert 'href="#ev-1"' in html and 'href="#ev-2"' in html
    assert 'id="ev-1"' in html and 'id="ev-2"' in html
    assert "ev-3" not in html


def test_evidence_panel_lists_the_quotes_in_order_with_a_text_label():
    html = render_result_html(make_result())
    panel = html[html.index("ptw-evidence") :]
    assert panel.index("quote a quote a") < panel.index("quote b quote b")
    assert panel.count("Found in page") == 2  # the state is written in words, not only in colour


def test_drafted_sections_are_labelled_and_flagged_in_words():
    html = render_result_html(make_result())
    assert "Draft" in html
    assert "uses a fact that was not confirmed" in html
    assert html.count("uses a fact that was not confirmed") == 1


def test_header_states_the_counts_and_how_many_claims_were_removed():
    html = render_result_html(make_result(total=4))
    assert "2 of 4 claims confirmed" in html
    assert "2 claims were removed" in html
    assert "removed" not in render_result_html(make_result(total=2))


def test_truncation_notice_only_appears_when_the_page_was_cut():
    assert "first part of the page" in render_result_html(make_result(truncated=True))
    assert "first part of the page" not in render_result_html(make_result(truncated=False))


def test_everything_that_came_from_the_page_or_the_model_is_escaped():
    hostile = '<script>alert(1)</script> "quoted" & <img src=x onerror=alert(2)>'
    result = Result(
        role="General",
        source=hostile,
        title=hostile,
        sections=[Section("Summary", "grounded", [Item(hostile, hostile)])],
        confirmed=1,
        total=1,
        truncated=False,
    )
    html = render_result_html(result)
    assert "<script" not in html and "<img" not in html
    assert "&lt;script&gt;" in html


def test_result_uses_semantic_landmarks():
    html = render_result_html(make_result())
    assert '<section class="ptw-result"' in html
    assert '<aside class="ptw-evidence"' in html
    assert "<ol" in html and "<h2" in html


def test_empty_state_explains_the_three_steps():
    html = render_empty_html()
    assert "Pick your role" in html and "checked" in html.lower()


def test_progress_shows_every_step_with_a_word_for_its_state():
    html = render_progress_html("asking")
    assert html.count("Done") == 1 and html.count("Working") == 1 and html.count("Waiting") == 1
    assert 'aria-live="polite"' in html


def test_progress_for_pasted_text_has_no_fetching_step():
    html = render_progress_html("asking", source_kind="paste")
    assert "Fetching" not in html and html.count("Done") == 0


def test_error_panel_is_an_alert_and_escapes_the_message():
    html = render_error_html("the site said <b>no</b>", hint="try again")
    assert 'role="alert"' in html
    assert "&lt;b&gt;no&lt;/b&gt;" in html and "<b>" not in html
    assert "try again" in html


def test_error_panel_capitalises_and_ends_with_a_full_stop():
    html = render_error_html("the site returned status 403")
    assert "The site returned status 403." in html


def test_blocked_pages_suggest_pasting_the_text():
    hint = error_hint("the site returned status 403 (the site blocks automated access)", "link")
    assert "paste the article text" in hint
    assert error_hint("the site returned status 403 (the site blocks automated access)", "paste") is None


def test_other_errors_get_a_specific_hint_or_none():
    assert "key" in error_hint("Groq rejected the API key, check the key and try again", "link")
    assert "minute" in error_hint("Groq says the rate limit was reached, wait a moment and try again", "link")
    assert error_hint("something unexpected", "link") is None


def test_role_hint_names_the_sections_and_marks_drafts():
    html = render_role_hint_html("teacher")
    assert "Key points" in html and "Discussion questions (draft)" in html
    assert "Key points (draft)" not in html


def test_provider_note_is_honest_about_what_was_tested():
    assert "tested" in provider_note_html("groq") and "not live-tested" not in provider_note_html("groq")
    assert "not live-tested" in provider_note_html("openai")
    assert "not live-tested" in provider_note_html("anthropic")
    assert re.search(r'href="https://console\.groq\.com', provider_note_html("groq"))


def test_an_example_result_says_no_model_was_used():
    from summarizer.models import Item, Result, Section

    result = Result(role="General (example)", source="Sample page", title="T", sections=[Section("Summary", "grounded", [Item("A", "quote a quote a")])], confirmed=1, total=1, truncated=False)
    html = render_result_html(result)
    assert "Example result" in html and "no model was used" in html
