import ipaddress
import socket

import pytest
import requests

from summarizer.reading import scraper
from summarizer.models import AppError


class FakeResponse:
    def __init__(self, text="", status_code=200, location=None):
        self.text = text
        self.status_code = status_code
        self.headers = {"Location": location} if location else {}

    @property
    def is_redirect(self):
        return "Location" in self.headers and self.status_code in (301, 302, 303, 307, 308)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(response=self)


@pytest.fixture(autouse=True)
def public_dns(monkeypatch):
    """Names resolve to a public address, so no test needs the network. Literal IP addresses stay as they are."""

    def fake_getaddrinfo(host, port, *args, **kwargs):
        try:
            ipaddress.ip_address(host)
            address = host
        except ValueError:
            address = "93.184.216.34"
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, 0))]

    monkeypatch.setattr(scraper.socket, "getaddrinfo", fake_getaddrinfo)


def serve(monkeypatch, response=None, error=None):
    def fake_get(url, headers=None, timeout=None, allow_redirects=True):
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

    def fake_get(url, headers=None, timeout=None, allow_redirects=True):
        seen["url"] = url
        return FakeResponse(PAGE)

    monkeypatch.setattr(scraper.requests, "get", fake_get)
    scraper.fetch_page("example.com/article")
    assert seen["url"] == "https://example.com/article"


@pytest.mark.parametrize("target", ["127.0.0.1:7860", "http://localhost/admin", "169.254.169.254/latest/meta-data", "10.0.0.5", "192.168.1.1/router", "[::1]/x"])
def test_addresses_inside_the_server_are_refused_and_never_requested(monkeypatch, target):
    calls = []
    monkeypatch.setattr(scraper.requests, "get", lambda *a, **k: calls.append(a) or FakeResponse(PAGE))
    if target.startswith("http://localhost"):
        monkeypatch.setattr(scraper.socket, "getaddrinfo", lambda host, port, *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 0))])
    with pytest.raises(AppError, match="not a public website"):
        scraper.fetch_page(target)
    assert calls == []


def test_a_public_name_that_points_to_a_private_address_is_refused(monkeypatch):
    monkeypatch.setattr(scraper.socket, "getaddrinfo", lambda host, port, *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.1.2.3", 0))])
    serve(monkeypatch, FakeResponse(PAGE))
    with pytest.raises(AppError, match="not a public website"):
        scraper.fetch_page("looks-public.example")


def test_a_redirect_to_a_private_address_is_refused(monkeypatch):
    seen = []

    def fake_get(url, headers=None, timeout=None, allow_redirects=True):
        seen.append((url, allow_redirects))
        return FakeResponse("", status_code=302, location="http://169.254.169.254/latest/meta-data")

    monkeypatch.setattr(scraper.requests, "get", fake_get)
    with pytest.raises(AppError, match="not a public website"):
        scraper.fetch_page("example.com")
    assert seen == [("https://example.com", False)]  # redirects are followed by us, one checked hop at a time


def test_a_redirect_to_a_public_page_is_followed(monkeypatch):
    responses = {"https://example.com": FakeResponse("", 301, location="/new"), "https://example.com/new": FakeResponse(PAGE)}
    monkeypatch.setattr(scraper.requests, "get", lambda url, headers=None, timeout=None, allow_redirects=True: responses[url])
    assert scraper.fetch_page("example.com").text == "Hello world."


def test_a_redirect_loop_stops(monkeypatch):
    monkeypatch.setattr(scraper.requests, "get", lambda url, **k: FakeResponse("", 302, location="/again"))
    with pytest.raises(AppError, match="redirected too many times"):
        scraper.fetch_page("example.com")
