import pytest
import requests

import scraper
from models import AppError


class FakeResponse:
    def __init__(self, text="", status_code=200):
        self.text = text
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(response=self)


def serve(monkeypatch, response=None, error=None):
    def fake_get(url, headers=None, timeout=None):
        if error is not None:
            raise error
        return response

    monkeypatch.setattr(scraper.requests, "get", fake_get)


PAGE = (
    "<html><head><title> Sample Page </title><script>var x = 1;</script></head>"
    "<body><nav>Menu</nav><header>Top</header><p>Hello world.</p>"
    "<footer>Bottom</footer></body></html>"
)


def test_fetch_page_returns_title_and_clean_text(monkeypatch):
    serve(monkeypatch, FakeResponse(PAGE))
    page = scraper.fetch_page("example.com")
    assert page.title == "Sample Page"
    assert page.text == "Hello world."
    assert page.truncated is False


def test_fetch_page_cuts_long_text_and_flags_it(monkeypatch):
    long_page = "<html><body><p>" + "word " * 3000 + "</p></body></html>"
    serve(monkeypatch, FakeResponse(long_page))
    page = scraper.fetch_page("example.com")
    assert len(page.text) == scraper.MAX_CHARS
    assert page.truncated is True


def test_http_error_message_includes_status_and_hint(monkeypatch):
    serve(monkeypatch, FakeResponse("", status_code=403))
    with pytest.raises(AppError, match=r"403 \(the site blocks automated access\)"):
        scraper.fetch_page("example.com")


def test_unknown_address_message(monkeypatch):
    err = requests.exceptions.ConnectionError("Failed to resolve 'x' ([Errno 8] nodename nor servname provided, or not known)")
    serve(monkeypatch, error=err)
    with pytest.raises(AppError, match="address was not found"):
        scraper.fetch_page("example.com")


def test_timeout_message(monkeypatch):
    serve(monkeypatch, error=requests.exceptions.Timeout())
    with pytest.raises(AppError, match="took too long"):
        scraper.fetch_page("example.com")


def test_page_without_body_is_an_error(monkeypatch):
    serve(monkeypatch, FakeResponse('{"a": 1}'))
    with pytest.raises(AppError, match="no readable content"):
        scraper.fetch_page("example.com")


def test_old_contract_still_returns_error_string(monkeypatch):
    serve(monkeypatch, FakeResponse("", status_code=404))
    assert scraper.fetch_website_contents("example.com").startswith("Error: the site returned status 404")


def test_old_contract_still_returns_title_and_text(monkeypatch):
    serve(monkeypatch, FakeResponse(PAGE))
    assert scraper.fetch_website_contents("example.com") == "Title: Sample Page\n\nHello world."


def test_a_link_without_https_is_fetched_over_https(monkeypatch):
    seen = {}

    def fake_get(url, headers=None, timeout=None):
        seen["url"] = url
        return FakeResponse(PAGE)

    monkeypatch.setattr(scraper.requests, "get", fake_get)
    scraper.fetch_page("example.com/article")
    assert seen["url"] == "https://example.com/article"
