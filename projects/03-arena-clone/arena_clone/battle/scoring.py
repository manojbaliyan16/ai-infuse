"""Head-to-head scoring. A pure function over the saved votes, so it can be tested with hand-worked numbers."""
from math import sqrt

from arena_clone.config import MIN_DECISIVE_VOTES
from arena_clone.models import Standing

Z = 1.96  # 95 percent


def wilson_interval(wins: int, n: int, z: float = Z) -> tuple[float, float] | None:
    """The Wilson score interval for a win rate. None when there are no decisive votes."""
    if n == 0:
        return None
    p = wins / n
    denominator = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denominator
    margin = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return max(0.0, centre - margin), min(1.0, centre + margin)


def standings(votes: list[dict], pair: tuple[str, str]) -> dict[str, Standing]:
    """votes: dicts with model_a, model_b (the order they were shown in) and choice (a, b, tie or both_bad)."""
    count = {model: {"wins": 0, "losses": 0, "ties": 0, "both_bad": 0} for model in pair}
    for vote in votes:
        a, b, choice = vote["model_a"], vote["model_b"], vote["choice"]
        if a not in count or b not in count:
            continue  # a vote about other models is not part of this pair's score
        if choice == "a":
            count[a]["wins"] += 1
            count[b]["losses"] += 1
        elif choice == "b":
            count[b]["wins"] += 1
            count[a]["losses"] += 1
        elif choice == "tie":
            count[a]["ties"] += 1
            count[b]["ties"] += 1
        elif choice == "both_bad":
            count[a]["both_bad"] += 1
            count[b]["both_bad"] += 1
    result = {}
    for model, c in count.items():
        decisive = c["wins"] + c["losses"]
        interval = wilson_interval(c["wins"], decisive)
        result[model] = Standing(
            model=model,
            decisive=decisive,
            win_rate=c["wins"] / decisive if decisive else None,
            low=interval[0] if interval else None,
            high=interval[1] if interval else None,
            **c,
        )
    return result


def verdict(table: dict[str, Standing], labels: dict[str, str], minimum: int = MIN_DECISIVE_VOTES) -> str:
    first, second = table.values()
    decisive = first.decisive  # every decisive vote is a win for one model and a loss for the other
    if decisive < minimum:
        noun = "vote" if decisive == 1 else "votes"
        return f"Too few votes to call a winner: {decisive} decisive {noun}, at least {minimum} needed."
    leader, other = (first, second) if first.wins >= second.wins else (second, first)
    if leader.low > other.high:
        return f"{labels[leader.model]} is ahead, and the two intervals do not overlap."
    return "No clear winner yet: the two intervals overlap."
