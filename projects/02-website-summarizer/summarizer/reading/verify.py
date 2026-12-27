import re
import unicodedata


_CITATION = re.compile(r"\[\s*(?:\d+|[a-z]|citation needed)\s*\]", re.IGNORECASE)
_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})
_DASHES = str.maketrans({"\u2013": "-", "\u2014": "-", "\u2212": "-"})


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = _CITATION.sub("", text)
    text = text.translate(_QUOTES).translate(_DASHES)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r" ([,.;:!?)\]])", r"\1", text)
    text = re.sub(r"([(\[]) ", r"\1", text)
    return text


MIN_QUOTE_CHARS = 8
MIN_QUOTE_WORDS = 2
_NUMBER = re.compile(r"\d[\d,.]*\d|\d")


def quote_in_page(quote: str, page: str) -> bool:
    q = normalize(quote).rstrip(".,;:!?")
    if len(q) < MIN_QUOTE_CHARS or len(q.split()) < MIN_QUOTE_WORDS:
        return False
    return q in normalize(page)


def numbers_in(text: str) -> list[str]:
    return [n.replace(",", "") for n in _NUMBER.findall(text)]


def numbers_supported(item_text: str, page: str) -> bool:
    wanted = numbers_in(normalize(item_text))
    available = set(numbers_in(normalize(page)))
    return all(n in available for n in wanted)
