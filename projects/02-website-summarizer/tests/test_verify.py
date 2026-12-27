from summarizer.reading.verify import normalize, numbers_in, numbers_supported, quote_in_page


def test_normalize_collapses_whitespace_and_lowercases():
    assert normalize("Hello\n\n  World") == "hello world"


def test_normalize_removes_space_before_punctuation():
    assert normalize("indentation\n,\nan") == "indentation, an"


def test_normalize_removes_citation_markers():
    assert normalize("a claim\n[\n38\n]\nhere") == "a claim here"
    assert normalize("a claim [citation needed] here") == "a claim here"


def test_normalize_unifies_curly_quotes_and_dashes():
    assert normalize("\u201cease\u2013of\u2014use\u201d") == '"ease-of-use"'


def test_normalize_handles_non_breaking_space():
    assert normalize("20\u00a0February") == "20 february"


# Real output of scraper.py for the Wikipedia Python page: split at every inline tag.
WIKI_SCRAPE = (
    'izes\ncode readability\n, simplicity, and ease-of-writing with the use of\n'
    'significant indentation\n,\n[\n38\n]\nan extensive ("batteries-included")\n'
    'standard library\n, and\ngarbage collection\n. Python supports'
)


def test_quote_found_in_broken_scraper_text():
    quote = 'significant indentation, an extensive ("batteries-included") standard library, and garbage collection'
    assert quote_in_page(quote, WIKI_SCRAPE)


def test_quote_not_in_page_is_rejected():
    assert not quote_in_page("Python was invented in 1850 by a committee", WIKI_SCRAPE)


def test_one_word_quote_is_rejected():
    assert not quote_in_page("python", WIKI_SCRAPE)


def test_very_short_quote_is_rejected():
    assert not quote_in_page("of the", "a list of the things")


def test_quote_may_end_with_punctuation_the_page_continues_past():
    page = "Python is a high-level, general-purpose programming language\nthat emphasizes code readability"
    assert quote_in_page("Python is a high-level, general-purpose programming language.", page)


def test_short_but_real_quote_is_accepted():
    assert quote_in_page("1 hr ago", "Story title\n1 hr ago\nWorld")


def test_numbers_in_ignores_thousands_separators_and_trailing_dots():
    assert numbers_in("20 Feb 1991, 1,000 users and $10.5bn.") == ["20", "1991", "1000", "10.5"]


def test_numbers_supported_when_all_numbers_are_on_the_page():
    page = "Python was first released on 20 February 1991."
    assert numbers_supported("Released in 1991", page)


def test_numbers_not_supported_when_a_number_is_invented():
    page = "Python was first released on 20 February 1991."
    assert not numbers_supported("Released in 1989", page)


def test_item_without_numbers_is_supported():
    assert numbers_supported("No numbers here", "anything")
