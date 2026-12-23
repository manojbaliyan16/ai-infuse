"""Take reasoning text out of an answer, so it cannot give the model away or fill the page."""
import re

_PAIR = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_CLOSE = re.compile(r"</think>", re.IGNORECASE)
_OPEN = re.compile(r"<think>.*", re.DOTALL | re.IGNORECASE)


def clean_answer(text: str | None) -> str:
    text = _PAIR.sub("", text or "")
    text = _CLOSE.split(text)[-1]  # reasoning that ends with no opening tag: keep only what follows it
    text = _OPEN.sub("", text)  # reasoning that never ends: drop the rest
    return text.strip()
