import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import requests
import truststore
from bs4 import BeautifulSoup

from summarizer.models import AppError, Page

# Use the operating system's certificate store, not the one bundled with requests.
# Some sites send an incomplete certificate chain (for example harman.com), which
# the bundled store rejects but the OS store accepts, like a browser does.
truststore.inject_into_ssl()

MAX_CHARS = 5000
MAX_REDIRECTS = 5
NOISE_TAGS = ["script", "style", "nav", "footer", "header", "img", "input"]

STATUS_HINTS = {
    401: "login required",
    403: "the site blocks automated access",
    404: "page not found",
    429: "too many requests, try again later",
    500: "server error on the site",
    503: "the site is unavailable",
}


def _require_public(url: str) -> None:
    """Refuse addresses that point inside the server (localhost, private networks, cloud metadata).

    A public deployment fetches whatever link a visitor types, so without this check a visitor could read
    pages that only the server itself can reach. Limit: a site could change its DNS answer between this
    check and the request itself (DNS rebinding), which this check does not stop.
    """
    host = urlparse(url).hostname
    if not host:
        raise AppError("the URL is not valid")
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        raise AppError("the website address was not found, check the spelling") from None
    for info in infos:
        if not ipaddress.ip_address(info[4][0].split("%")[0]).is_global:
            raise AppError("this address is not a public website")


def _fetch_html(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    try:
        # Redirects are followed here, one hop at a time, so every hop passes the public-address check.
        for _ in range(MAX_REDIRECTS + 1):
            _require_public(url)
            response = requests.get(url, headers=headers, timeout=15, allow_redirects=False)
            if not response.is_redirect:
                break
            url = urljoin(url, response.headers["Location"])
        else:
            raise AppError("the site redirected too many times")
        response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code
        hint = STATUS_HINTS.get(status, "the site refused the request")
        raise AppError(f"the site returned status {status} ({hint})") from None
    except requests.exceptions.Timeout:
        raise AppError("the site took too long to respond (15 second limit)") from None
    except requests.exceptions.SSLError:
        raise AppError("secure connection (SSL) failed, the site's security certificate could not be verified") from None
    except requests.exceptions.ConnectionError as e:
        if "resolve" in str(e) or "nodename" in str(e):
            raise AppError("the website address was not found, check the spelling") from None
        raise AppError("could not connect to the site, check your internet") from None
    except (requests.exceptions.InvalidURL, requests.exceptions.MissingSchema):
        raise AppError("the URL is not valid") from None
    except requests.exceptions.RequestException as e:
        raise AppError(f"the request failed ({type(e).__name__})") from None
    return response.text


def fetch_page(url: str) -> Page:
    """Return the cleaned page, or raise AppError with a message safe to show."""
    soup = BeautifulSoup(_fetch_html(url), "html.parser")

    for element in soup.find_all(NOISE_TAGS):
        element.decompose()

    if soup.body is None:
        raise AppError("no readable content on this page")

    title = soup.title.text.strip() if soup.title else "No title found"
    text = soup.body.get_text(separator="\n", strip=True)
    return Page(title=title, text=text[:MAX_CHARS], truncated=len(text) > MAX_CHARS)


def fetch_website_contents(url: str) -> str:
    """Original contract, kept for summarize.py: 'Title: ...' text or 'Error: ...'."""
    try:
        page = fetch_page(url)
    except AppError as e:
        return f"Error: {e}"
    return f"Title: {page.title}\n\n{page.text}"
