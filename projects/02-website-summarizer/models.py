from dataclasses import dataclass, field


class AppError(Exception):
    """A known problem with a message that is safe to show to the user."""


class EmptyAnswerError(AppError):
    """The provider answered with no text. Worth one retry."""


class UnreadableAnswerError(AppError):
    """The model answered, but not in the JSON shape we asked for. Worth one retry."""


@dataclass
class Page:
    title: str
    text: str
    truncated: bool


@dataclass
class Item:
    text: str
    quote: str = ""
    facts: list[str] = field(default_factory=list)
    flagged: bool = False


@dataclass
class Section:
    heading: str
    kind: str  # "grounded" or "drafted"
    items: list[Item]


@dataclass
class Result:
    role: str
    source: str
    title: str
    sections: list[Section]
    confirmed: int
    total: int
    truncated: bool
