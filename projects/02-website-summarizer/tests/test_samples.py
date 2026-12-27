import pytest

from summarizer.models import AppError
from summarizer.answering.presets import TONES
from summarizer.answering.samples import SAMPLES, demo_result, find_sample
from summarizer.reading.scraper import MAX_CHARS
from summarizer.answering.engine import verify_sections


def test_there_are_three_samples_with_readable_text():
    assert list(SAMPLES) == ["startup", "news", "blog"]
    for sample in SAMPLES.values():
        assert 300 <= len(sample.text) <= MAX_CHARS, sample.id
        assert sample.label and sample.title


def test_every_example_has_every_personality():
    for sample in SAMPLES.values():
        assert set(sample.examples) == set(TONES), sample.id


def test_every_example_quote_and_number_is_really_on_the_sample_page():
    """The example is pre-written, so it must pass the same check as a model answer."""
    for sample in SAMPLES.values():
        for tone, sections in sample.examples.items():
            checked, confirmed, total = verify_sections(sections, sample.text)
            assert total >= 3 and confirmed == total, (sample.id, tone)


def test_the_wording_differs_between_personalities_but_the_quotes_do_not():
    for sample in SAMPLES.values():
        texts = {tone: [i.text for i in s[0].items] for tone, s in sample.examples.items()}
        quotes = {tone: [i.quote for i in s[0].items] for tone, s in sample.examples.items()}
        assert len({tuple(t) for t in texts.values()}) == len(TONES), sample.id
        assert len({tuple(q) for q in quotes.values()}) == 1, sample.id


def test_demo_result_is_a_confirmed_result_labelled_as_an_example():
    result = demo_result("news", "snarky")
    assert result.confirmed == result.total >= 3
    assert result.role == "General (example)" and result.source == "Sample page"
    assert result.truncated is False


def test_demo_result_refuses_unknown_ids_and_personalities():
    with pytest.raises(AppError):
        demo_result("nope", "friendly")
    with pytest.raises(AppError):
        demo_result("news", "pirate")


def test_find_sample_matches_the_exact_text_even_with_extra_whitespace():
    sample = SAMPLES["blog"]
    assert find_sample(sample.text) == "blog"
    assert find_sample("\n  " + sample.text + "  \n") == "blog"
    assert find_sample(sample.text + " plus a change") is None
    assert find_sample("") is None
