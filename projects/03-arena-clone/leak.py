"""Spot an answer that names its own maker. The page then warns that the blind is weaker for that battle."""
import re

_NAMES = re.compile(r"\b(openai|chatgpt|gpt|alibaba|qwen|tongyi)\b", re.IGNORECASE)


def names_itself(text: str | None) -> bool:
    return bool(_NAMES.search(text or ""))
