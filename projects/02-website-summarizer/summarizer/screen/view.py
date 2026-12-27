"""Pure functions that turn data into HTML strings. No Gradio here, so every screen can be tested as plain text.

Everything that comes from a web page or from a model goes through escape(). Never put such text into HTML without it.
"""
from html import escape

from summarizer.models import Result
from summarizer.answering.presets import PRESETS


STEPS = [
    ("fetching", "Fetching the page"),
    ("asking", "Reading it with the model"),
    ("checking", "Checking every quote against the page"),
]
BLOCKED_HINTS = ("blocks automated access", "no readable content", "not have enough readable content", "login required")


def _sentence(message: str) -> str:
    message = message.strip()
    message = message[:1].upper() + message[1:]
    return message if message.endswith((".", "!", "?")) else message + "."


def render_empty_html() -> str:
    return (
        '<section class="ptw-empty" aria-label="How it works">'
        "<h2>How it works</h2>"
        "<ol>"
        "<li>Pick your role.</li>"
        "<li>Paste a link or the article text. A link does not need https://.</li>"
        "<li>Get work output. Each fact comes with a quote from the page, checked by the app.</li>"
        "</ol>"
        "</section>"
    )


def render_progress_html(step: str, source_kind: str = "link") -> str:
    steps = [s for s in STEPS if source_kind != "paste" or s[0] != "fetching"]
    names = [name for name, _ in steps]
    if step not in names:
        raise ValueError(f"unknown step: {step}")
    current = names.index(step)
    items = []
    for index, (_, label) in enumerate(steps):
        state = "Done" if index < current else "Working" if index == current else "Waiting"
        items.append(f'<li class="ptw-step ptw-step-{state.lower()}"><span class="ptw-step-state">{state}</span> {escape(label)}</li>')
    return f'<section class="ptw-progress" aria-live="polite" aria-label="Progress"><h2>In progress</h2><ol>{"".join(items)}</ol></section>'


def render_error_html(message: str, hint: str | None = None) -> str:
    hint_html = f'<p class="ptw-hint">{escape(hint)}</p>' if hint else ""
    return (
        '<section class="ptw-error" role="alert">'
        "<h2>That did not work</h2>"
        f"<p>{escape(_sentence(message))}</p>{hint_html}"
        "</section>"
    )


def error_hint(message: str, source_kind: str) -> str | None:
    lower = message.lower()
    if source_kind == "link" and any(key in lower for key in BLOCKED_HINTS):
        return "Open the page in your browser, copy the article text, and paste the article text into the box instead."
    if "api key" in lower and ("rejected" in lower or "enter your" in lower):
        return "Check that you pasted the key for the provider you selected, with no extra spaces."
    if "rate limit" in lower:
        return "Wait about a minute and try again."
    return None


def render_role_hint_html(role: str) -> str:
    preset = PRESETS[role]
    sections = ", ".join(f"{s.heading} (draft)" if s.kind == "drafted" else s.heading for s in preset.sections)
    return f'<p class="ptw-role-hint"><strong>{escape(preset.label)}.</strong> {escape(preset.description)}. You get: {escape(sections)}.</p>'


def provider_note_html(provider: str) -> str:
    notes = {
        "groq": 'Live-tested with this app. Get a free key at <a href="https://console.groq.com" target="_blank" rel="noopener noreferrer">console.groq.com</a>.',
        "openai": 'This provider is not live-tested: the code supports it, but it has not been tried with a real key. Enter a model name. Keys come from <a href="https://platform.openai.com" target="_blank" rel="noopener noreferrer">platform.openai.com</a>.',
        "anthropic": "This provider is not live-tested: the code supports it, but it has not been tried with a real key. Get a key from your Anthropic account.",
    }
    return f'<p class="ptw-note">{notes[provider]}</p>'


def render_result_html(result: Result) -> str:
    removed = result.total - result.confirmed
    header = [
        '<header class="ptw-result-head">',
        f"<h2>{escape(result.title)}</h2>",
        f'<p class="ptw-meta">Role: {escape(result.role)}. Source: {escape(result.source)}.</p>',
        f'<p class="ptw-score" role="status">{result.confirmed} of {result.total} claims confirmed against the page.</p>',
    ]
    if removed:
        noun = "claim was" if removed == 1 else "claims were"
        header.append(f'<p class="ptw-note">{removed} {noun} removed because their quotes were not found on the page.</p>')
    if result.role.endswith("(example)"):
        header.append('<p class="ptw-note">Example result: written in advance for this sample page, no model was used. Every quote is still checked against the page.</p>')
    if result.truncated:
        header.append('<p class="ptw-note">Based on the first part of the page only, because the page was cut at the size limit.</p>')
    header.append("</header>")

    main, evidence = [], []
    for section in result.sections:
        if section.kind == "grounded":
            main.append(f"<h3>{escape(section.heading)}</h3><ul>")
            for item in section.items:
                evidence.append(item.quote)
                n = len(evidence)
                main.append(f'<li>{escape(item.text)} <sup><a href="#ev-{n}" aria-label="Evidence {n}">{n}</a></sup></li>')
            main.append("</ul>")
        else:
            main.append(f'<h3>{escape(section.heading)} <span class="ptw-draft">Draft</span></h3><ul>')
            for item in section.items:
                note = ' <span class="ptw-chip ptw-chip-warn">uses a fact that was not confirmed</span>' if item.flagged else ""
                main.append(f"<li>{escape(item.text)}{note}</li>")
            main.append("</ul>")

    panel = ['<aside class="ptw-evidence" aria-label="Evidence from the page"><h3>Evidence from the page</h3><ol>']
    for n, quote in enumerate(evidence, start=1):
        panel.append(f'<li id="ev-{n}"><q>{escape(quote)}</q> <span class="ptw-chip ptw-chip-ok">Found in page</span></li>')
    panel.append("</ol></aside>")

    return (
        '<section class="ptw-result" aria-label="Result">'
        + "".join(header)
        + '<div class="ptw-grid"><div class="ptw-main">'
        + "".join(main)
        + "</div>"
        + "".join(panel)
        + "</div></section>"
    )
