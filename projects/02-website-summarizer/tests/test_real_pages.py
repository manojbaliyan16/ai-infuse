from pathlib import Path

import pytest

from summarizer.reading.verify import quote_in_page

FIXTURES = Path(__file__).parent / "fixtures"
CASES = ["wikipedia_python", "paulgraham_greatwork"]


@pytest.mark.parametrize("name", CASES)
def test_at_least_90_percent_of_honest_quotes_are_confirmed(name):
    page_file = FIXTURES / f"{name}.txt"
    quotes_file = FIXTURES / f"{name}_quotes.txt"
    if not (page_file.exists() and quotes_file.exists()):
        pytest.skip("fixtures not created yet, see Task 10")

    page = page_file.read_text(encoding="utf-8")
    quotes = [line.strip() for line in quotes_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(quotes) >= 10, "copy at least 10 quotes"

    missed = [q for q in quotes if not quote_in_page(q, page)]
    rate = 1 - len(missed) / len(quotes)
    assert rate >= 0.9, f"only {rate:.0%} confirmed, missed: {missed}"
