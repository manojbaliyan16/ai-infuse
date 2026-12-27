from summarizer.models import Item, Result, Section
from summarizer.screen.render import result_to_markdown


def make_result(truncated=False):
    return Result(
        role="Teacher",
        source="example.com",
        title="Sample Page",
        sections=[
            Section("Key points", "grounded", [Item("Fact A", "quote a quote a"), Item("Fact B", "quote b quote b")]),
            Section("Discussion questions", "drafted", [Item("Why?", facts=["x"], flagged=True), Item("How?")]),
        ],
        confirmed=2,
        total=3,
        truncated=truncated,
    )


def test_grounded_items_get_numbered_references_and_an_evidence_list():
    md = result_to_markdown(make_result())
    assert "- Fact A [1]" in md
    assert "- Fact B [2]" in md
    assert '1. "quote a quote a"' in md
    assert '2. "quote b quote b"' in md


def test_drafted_sections_are_labelled_and_flagged():
    md = result_to_markdown(make_result())
    assert "## Discussion questions (Draft)" in md
    assert "- Why? (uses a fact that was not confirmed)" in md
    assert "- How?\n" in md


def test_header_shows_counts_and_truncation_notice():
    md = result_to_markdown(make_result(truncated=True))
    assert md.startswith("# Sample Page")
    assert "2 of 3 claims confirmed" in md
    assert "first part of the page only" in md
    assert "first part of the page only" not in result_to_markdown(make_result(truncated=False))
