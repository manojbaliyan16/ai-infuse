"""Pure functions that turn data into HTML. Nothing from a model or from the user goes into HTML without escape()."""
from html import escape

from arena_clone.config import MAX_TOKENS
from arena_clone.models import Standing

CHOICE_TEXT = {
    "a": "You chose: Answer A is better.",
    "b": "You chose: Answer B is better.",
    "tie": "You chose: Tie.",
    "both_bad": "You chose: Both bad.",
}


def _text(value: str) -> str:
    return escape(value).replace("\n", "<br>")


def _sentence(message: str) -> str:
    message = message.strip()
    message = message[:1].upper() + message[1:]
    return message if message.endswith((".", "!", "?")) else message + "."


def _percent(value: float) -> str:
    return f"{round(value * 100)}%"


def render_empty_html() -> str:
    return (
        '<section class="arena-card" aria-label="How it works"><h2>How it works</h2><ol>'
        "<li>Type a prompt.</li>"
        "<li>Two real models answer it. You are not told which model wrote which answer.</li>"
        "<li>Vote for the better answer, then see who wrote what and the score so far.</li>"
        "</ol></section>"
    )


def render_progress_html() -> str:
    return (
        '<section class="arena-card" aria-live="polite" aria-label="Progress"><h2>In progress</h2>'
        "<p>Asking both models. This takes a few seconds.</p></section>"
    )


def render_error_html(message: str) -> str:
    return f'<section class="arena-card arena-error" role="alert"><h2>That did not work</h2><p>{escape(_sentence(message))}</p></section>'


def render_answers_html(answer_a: str, answer_b: str) -> str:
    def card(letter: str, text: str) -> str:
        return f'<article class="arena-card arena-answer" aria-label="Answer {letter}"><h3>Answer {letter}</h3><div class="arena-text">{_text(text)}</div></article>'

    return f'<section class="arena-grid" aria-label="The two answers">{card("A", answer_a)}{card("B", answer_b)}</section>'


def render_notice_html(started) -> str:
    notes = []
    if started.leak_notice:
        notes.append("One answer may name the model that wrote it. If you can tell which one, the blind is weaker for this battle.")
    if started.truncated:
        notes.append(f"An answer was cut at the length cap of {MAX_TOKENS} tokens.")
    if started.battles_left is not None:
        notes.append(f"Battles left today at your Groq limit: {started.battles_left}.")
    return "".join(f'<p class="arena-note">{escape(note)}</p>' for note in notes)


def render_reveal_html(reveal) -> str:
    return (
        '<section class="arena-card arena-reveal" aria-label="The reveal"><h2>The reveal</h2>'
        f"<p>{escape(CHOICE_TEXT[reveal.choice])}</p>"
        f"<p>Answer A was <strong>{escape(reveal.label_a)}</strong>. Answer B was <strong>{escape(reveal.label_b)}</strong>.</p></section>"
    )


def render_scoreboard_html(table: dict[str, Standing], verdict_text: str, labels: dict[str, str]) -> str:
    rows = []
    for model, s in table.items():
        rate = "no decisive votes yet" if s.win_rate is None else f"{_percent(s.win_rate)} ({_percent(s.low)} to {_percent(s.high)})"
        rows.append(
            f'<tr><th scope="row">{escape(labels.get(model, model))}</th>'
            f"<td>{s.wins}</td><td>{s.losses}</td><td>{s.ties}</td><td>{s.both_bad}</td><td>{escape(rate)}</td></tr>"
        )
    return (
        '<section class="arena-card" aria-label="Score so far"><h2>Score so far</h2>'
        '<p class="arena-note">These are your votes only, so the score shows your taste, not a general ranking.</p>'
        '<div class="arena-table-wrap"><table class="arena-table"><thead><tr><th scope="col">Model</th><th scope="col">Wins</th><th scope="col">Losses</th>'
        '<th scope="col">Ties</th><th scope="col">Both bad</th><th scope="col">Win rate (95% interval)</th></tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table></div>"
        f'<p class="arena-verdict">{escape(verdict_text)}</p></section>'
    )
