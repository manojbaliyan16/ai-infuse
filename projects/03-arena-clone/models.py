from dataclasses import dataclass


class AppError(Exception):
    """A known problem with a message that is safe to show to the user."""


@dataclass
class Answer:
    text: str
    truncated: bool = False
    requests_left: int | None = None  # Groq's daily requests left for this model, from the response headers


@dataclass
class Battle:
    id: str
    prompt: str
    model_a: str  # the model shown as Answer A, which is chosen at random for each battle
    model_b: str
    answer_a: str
    answer_b: str
    status: str = "pending"  # pending, voted or void


@dataclass
class Standing:
    model: str
    wins: int
    losses: int
    ties: int
    both_bad: int
    decisive: int  # wins plus losses: ties and "both bad" do not count
    win_rate: float | None
    low: float | None  # 95 percent Wilson interval around the win rate
    high: float | None
