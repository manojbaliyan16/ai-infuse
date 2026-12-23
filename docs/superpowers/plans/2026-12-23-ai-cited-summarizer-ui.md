# AI Cited Summarizer UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Put a professional, accessible, Studio-styled page in front of the verified engine, so a person can pick a role, paste a link or text, and read a result whose every claim shows its quote.

**Architecture:** Pure view functions (`view.py`) produce every screen as an escaped HTML string. One handler (`handlers.py`) runs the engine in a thread and streams progress. `ui.py` only lays out controls and wires events. `theme.py` and `tokens.py` hold the look. The engine and the model are injected, so the whole page is tested with a fake engine and no key.

**Tech Stack:** Python 3.12, Gradio 6.34 (`theme`, `css`, `head` go to `launch()`), pytest, `gradio_client` for the end-to-end test.

**Spec:** `docs/superpowers/specs/2026-12-23-ai-cited-summarizer-design.md`. **Engine plan (done first):** `docs/superpowers/plans/2026-12-23-ai-cited-summarizer-engine.md`.

**How you work (learner mode):** you type each test from the code shown, watch it fail, then write the implementation before opening the collapsed reference. All commands run from `AI-Infuse/projects/02-website-summarizer`.

**Verified:** all 12 tasks were replayed in a fresh folder seeded with the Plan 1 project (67 passed, 2 skipped in 0.79s). Each test failed for the stated reason before its code existed and passed after. A mutation check (Task 12) then broke the code in 19 places and every break was caught. The look was iterated with real screenshots during planning (desktop, a true 390px phone viewport, empty, progress, result, error states), and a headless-Chrome click-through confirmed the wiring. **Not verified:** a real model through this UI (needs your Groq quota, run it once by hand), a screen-reader session, and any browser other than Chrome.

## Global Constraints

- Gradio 6.34: `theme`, `css`, `head`, `footer_links` are arguments of `launch()`. The `gr.Blocks` constructor does not accept them.
- Colours come only from `tokens.py`. Text pairs reach 4.5:1 and control edges and the focus ring reach 3:1, enforced by tests.
- Anything from a web page or a model is escaped before it goes into HTML.
- The API key is a password field, is used for one request, is never stored, never logged, and never shown. Unexpected exceptions show a generic message, never their own text.
- The page stays light on a dark-mode system (the `_dark` theme values equal the light ones).
- Unit and end-to-end tests use a fake engine: no key, no model, no internet. The unit tests never start a browser. Only Task 11 uses Chrome.
- OpenAI and Anthropic are labelled "not live-tested" in the interface until a real key has been used.
- No emoji. No em-dashes. You decide how to commit; stage explicit paths and add no `Co-Authored-By` line. Do not commit `.env`.

## File Structure

```
projects/02-website-summarizer/
  tokens.py      colours and the contrast maths
  theme.py       build_theme(), CSS, HEAD
  view.py        every screen as an escaped HTML string
  handlers.py    generate(): validation, streaming progress, results, errors, markdown file
  ui.py          build_app(): layout and event wiring
  app.py         launch_kwargs(), main()
  presets.py     (modified) STYLES and build_system_prompt(preset, style)
  engine.py      (modified) run(..., style, on_step)
  dev/           cdp.py, preview.py, browser_check.py, shoot.sh, mutate.py (not part of the app)
  tests/         test_tokens, test_view, test_handlers, test_theme, test_ui, test_app_e2e (+ two changed files)
```

Not in this plan (Plan 3, shipping): the project README with limits, a demo GIF made from a real run, the `.env` and history check, the Hugging Face Spaces deploy, the LinkedIn post. The README must not show the invented sample text from `dev/preview.py` as a real result.

---

### Task 1: Design tokens and contrast checks

**Files:**
- Create: `tests/test_tokens.py`
- Create: `tokens.py`

**Interfaces:**
- Consumes: nothing
- Produces: `tokens.TOKENS: dict[str, str]`, `tokens.TEXT_PAIRS`, `tokens.UI_PAIRS`, `tokens.contrast_ratio(foreground: str, background: str) -> float`

Every colour in the app lives in one dictionary. The CSS and the theme read from it, so they cannot drift apart. The tests refuse any colour pair that is too faint to read, which protects the accessibility goal from later edits.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_tokens.py`:

````python
import re

from tokens import TEXT_PAIRS, TOKENS, UI_PAIRS, contrast_ratio


def test_contrast_ratio_matches_the_wcag_reference_values():
    assert round(contrast_ratio("#000000", "#ffffff"), 1) == 21.0
    assert contrast_ratio("#777777", "#777777") == 1.0


def test_every_token_is_a_hex_colour():
    for name, value in TOKENS.items():
        assert re.fullmatch(r"#[0-9a-f]{6}", value), name


def test_every_text_pair_reaches_4_5_to_1():
    for foreground, background in TEXT_PAIRS:
        ratio = contrast_ratio(TOKENS[foreground], TOKENS[background])
        assert ratio >= 4.5, f"{foreground} on {background} is only {ratio:.2f}"


def test_every_control_and_focus_pair_reaches_3_to_1():
    for foreground, background in UI_PAIRS:
        ratio = contrast_ratio(TOKENS[foreground], TOKENS[background])
        assert ratio >= 3.0, f"{foreground} on {background} is only {ratio:.2f}"


def test_the_soft_border_is_decorative_only():
    # It is deliberately too faint to mark the edge of a control, so it must not be listed as one.
    assert contrast_ratio(TOKENS["border_soft"], TOKENS["surface"]) < 3.0
    assert all(foreground != "border_soft" for foreground, _ in UI_PAIRS)
````

- [ ] **Step 2: Run it and watch it fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_tokens.py`

Expected: FAIL, with `No module named 'tokens'`

- [ ] **Step 3: Write the implementation**

Two WCAG rules are encoded here: text needs a 4.5:1 contrast against its background, and the edge of a control (an input, a button, the keyboard focus ring) needs 3:1. The faint `border_soft` colour is deliberately too pale to mark a control, and a test says so.

<details>
<summary>Reference implementation</summary>

````python
"""Design tokens for the Studio style. One place for every colour, so the CSS and the theme cannot drift apart."""

TOKENS = {
    "page": "#faf6ef",
    "surface": "#fffdf9",
    "text": "#2a2520",
    "muted": "#6b6050",
    "accent": "#c2410c",
    "accent_hover": "#9a3412",
    "on_accent": "#ffffff",
    "border_control": "#8a7e6c",  # inputs and buttons: must reach 3:1 against the surface
    "border_soft": "#eadfcc",  # decorative dividers only, never the edge of a control
    "verified_text": "#35502a",
    "verified_bg": "#e8f0e2",
    "warning_text": "#7a3f06",
    "warning_bg": "#fbebd3",
    "error_text": "#8a1c14",
    "error_bg": "#fdecea",
}

# Text pairs (foreground, background) that must reach 4.5:1 (WCAG AA for normal text).
TEXT_PAIRS = [
    ("text", "page"),
    ("text", "surface"),
    ("muted", "page"),
    ("muted", "surface"),
    ("on_accent", "accent"),
    ("on_accent", "accent_hover"),
    ("accent", "page"),
    ("accent", "surface"),
    ("verified_text", "verified_bg"),
    ("warning_text", "warning_bg"),
    ("error_text", "error_bg"),
]

# Non-text pairs that must reach 3:1 (WCAG 1.4.11): control borders and the keyboard focus ring.
UI_PAIRS = [
    ("border_control", "surface"),
    ("border_control", "page"),
    ("accent", "page"),
    ("accent", "surface"),
]


def _linear(channel: int) -> float:
    value = channel / 255
    return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4


def luminance(color: str) -> float:
    r, g, b = (int(color.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _linear(r) + 0.7152 * _linear(g) + 0.0722 * _linear(b)


def contrast_ratio(foreground: str, background: str) -> float:
    lighter, darker = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)
````

</details>

- [ ] **Step 4: Run the tests and watch them pass**

Run: `../../.venv/bin/python -m pytest -q tests/test_tokens.py`

Expected: PASS (5 passed in 0.00s)

- [ ] **Step 5: Commit (optional)**

You decide whether and how to commit. `AI-Infuse` is its own repository, so use whatever checks it uses. If you want a plain command, stage explicit paths and add no `Co-Authored-By` line:

````bash
cd ../.. && git add projects/02-website-summarizer/tokens.py projects/02-website-summarizer/tests/test_tokens.py && git commit -m "feat: design tokens with contrast checks" && cd projects/02-website-summarizer
````

### Task 2: Summary styles for the General role

**Files:**
- Modify: `tests/test_presets.py`
- Modify: `presets.py`

**Interfaces:**
- Consumes: `presets.build_system_prompt(preset)` from Plan 1
- Produces: `presets.STYLES: dict[str, str]` with keys `short detailed bullets`; `presets.build_system_prompt(preset: Preset, style: str | None = None) -> str` (raises `AppError` for an unknown style; only the General role uses a style)

- [ ] **Step 1: Write the failing tests**

Replace the first line of `tests/test_presets.py` with:

````python
import pytest

from models import AppError
from presets import PRESETS, STYLES, build_system_prompt
````

Append:

````python
def test_general_role_follows_the_chosen_style():
    short = build_system_prompt(PRESETS["general"], style="short")
    bullets = build_system_prompt(PRESETS["general"], style="bullets")
    detailed = build_system_prompt(PRESETS["general"], style="detailed")
    assert short != bullets != detailed
    assert STYLES["bullets"] in bullets
    assert STYLES["detailed"] in detailed


def test_other_roles_ignore_the_style():
    assert build_system_prompt(PRESETS["teacher"], style="bullets") == build_system_prompt(PRESETS["teacher"])


def test_an_unknown_style_is_rejected():
    with pytest.raises(AppError, match="summary style"):
        build_system_prompt(PRESETS["general"], style="poem")
````

- [ ] **Step 2: Run it and watch it fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_presets.py`

Expected: FAIL, with `cannot import name 'STYLES'`

- [ ] **Step 3: Write the implementation**

In `presets.py`, add the import below the first line, then replace `build_system_prompt` with the version below it:

````python
from dataclasses import dataclass

from models import AppError
````

<details>
<summary>Reference implementation</summary>

````python
STYLES = {
    "short": "2 or 3 statements that summarize the page",
    "detailed": "6 to 8 statements that summarize the page, covering its main sections",
    "bullets": "3 to 5 short statements, each under 15 words",
}


def build_system_prompt(preset: Preset, style: str | None = None) -> str:
    """Only the General role has a style. Other roles ignore it."""
    if style is not None and style not in STYLES:
        raise AppError("choose a summary style from the list")
    lines = [BASE_RULES, "", f"Role: {preset.label}. Produce these sections, in this order:"]
    for spec in preset.sections:
        instruction = STYLES[style] if preset.id == "general" and style else spec.instruction
        lines.append(f'- "{spec.heading}" ({spec.kind}): {instruction}')
    return "\n".join(lines)
````

</details>

- [ ] **Step 4: Run the tests and watch them pass**

Run: `../../.venv/bin/python -m pytest -q`

Expected: PASS (75 passed, 2 skipped in 0.74s)

- [ ] **Step 5: Commit (optional)**

You decide whether and how to commit. `AI-Infuse` is its own repository, so use whatever checks it uses. If you want a plain command, stage explicit paths and add no `Co-Authored-By` line:

````bash
cd ../.. && git add projects/02-website-summarizer/presets.py projects/02-website-summarizer/tests/test_presets.py && git commit -m "feat: add short, detailed and bullets styles for the General role" && cd projects/02-website-summarizer
````

### Task 3: Engine: style option and real progress steps

**Files:**
- Modify: `tests/test_engine.py`
- Modify: `engine.py`

**Interfaces:**
- Consumes: `presets.STYLES`, `presets.build_system_prompt(preset, style)` from Task 2
- Produces: `engine.run(..., style: str | None = None, on_step=None, ...)`. `on_step` is called with `"fetching"` (links only), then `"asking"`, then `"checking"`. An unknown style raises `AppError` before anything is fetched.

The progress screen must show what is really happening, so the engine reports its own steps. Nothing is faked.

- [ ] **Step 1: Write the failing tests**

In `tests/test_engine.py`, change the line `from presets import PRESETS` to:

````python
from presets import PRESETS, STYLES
````

Append:

````python
# --- style and progress steps ---------------------------------------------------


def test_run_sends_the_chosen_style_for_the_general_role():
    gen = Generator(model_answer(section("Summary", item("Released 1991", GOOD_QUOTE))))
    go(gen, style="bullets")
    assert STYLES["bullets"] in gen.calls[0]["system"]


def test_run_rejects_an_unknown_style_before_fetching():
    def must_not_fetch(url):
        raise AssertionError("fetch was called")

    with pytest.raises(AppError, match="summary style"):
        go(Generator(model_answer()), style="poem", fetch=must_not_fetch)


def test_run_reports_each_step_for_a_link():
    steps = []
    gen = Generator(model_answer(section("Summary", item("Released 1991", GOOD_QUOTE))))
    go(gen, on_step=steps.append)
    assert steps == ["fetching", "asking", "checking"]


def test_run_skips_the_fetching_step_for_pasted_text():
    steps = []
    gen = Generator(model_answer(section("Summary", item("Released 1991", GOOD_QUOTE))))
    go(gen, url=None, text=PAGE_TEXT, on_step=steps.append)
    assert steps == ["asking", "checking"]
````

- [ ] **Step 2: Run it and watch it fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_engine.py`

Expected: FAIL, with `unexpected keyword argument 'style'`

- [ ] **Step 3: Write the implementation**

In `engine.py`, change the `presets` import line to `from presets import PRESETS, STYLES, Preset, build_system_prompt`, then replace the whole `run` function. The changes are the two new parameters, the style check, the `notify` helper, three `notify(...)` calls, and passing `style` to `build_system_prompt`.

<details>
<summary>Reference implementation of `run`</summary>

````python
def run(
    *,
    role: str,
    provider: str,
    api_key: str,
    url: str | None = None,
    text: str | None = None,
    model: str | None = None,
    style: str | None = None,
    on_step=None,
    fetch=fetch_page,
    generator=generate,
) -> Result:
    preset = PRESETS.get(role)
    if preset is None:
        raise AppError("choose a role from the list")

    if style is not None and style not in STYLES:
        raise AppError("choose a summary style from the list")
    notify = on_step or (lambda step: None)

    has_url = bool(url and url.strip())
    has_text = bool(text and text.strip())
    if has_url == has_text:
        raise AppError("give either a URL or pasted text, not both")

    if has_url:
        source = url.strip()
        notify("fetching")
        page = fetch(source)
    else:
        source = "Pasted text"
        cleaned = text.strip()
        page = Page(title=source, text=cleaned[:MAX_CHARS], truncated=len(cleaned) > MAX_CHARS)

    system = build_system_prompt(preset, style)
    user = f"<page>\n{page.text}\n</page>"
    notify("asking")
    sections = _ask_model(generator, provider, api_key, system, user, model, preset)

    notify("checking")
    checked, confirmed, total = verify_sections(sections, page.text)
    if total == 0:
        raise AppError("the page does not have enough readable content for this role")
    if confirmed == 0:
        raise AppError("could not produce a verified output, none of the model's quotes were found on the page")

    return Result(
        role=preset.label,
        source=source,
        title=page.title,
        sections=checked,
        confirmed=confirmed,
        total=total,
        truncated=page.truncated,
    )
````

</details>

- [ ] **Step 4: Run the whole suite and watch it pass**

Run: `../../.venv/bin/python -m pytest -q`

Expected: PASS (79 passed, 2 skipped in 0.71s)

- [ ] **Step 5: Commit (optional)**

You decide whether and how to commit. `AI-Infuse` is its own repository, so use whatever checks it uses. If you want a plain command, stage explicit paths and add no `Co-Authored-By` line:

````bash
cd ../.. && git add projects/02-website-summarizer/engine.py projects/02-website-summarizer/tests/test_engine.py && git commit -m "feat: engine style option and progress steps" && cd projects/02-website-summarizer
````

### Task 4: The result screen as HTML

**Files:**
- Create: `tests/test_view.py`
- Create: `view.py`

**Interfaces:**
- Consumes: `models.Result`, `Section`, `Item`
- Produces: `view.render_result_html(result: Result) -> str`: the two-column result. Numbered references on the left, the evidence panel on the right, every state written in words.

`view.py` holds pure functions that turn data into HTML strings. There is no Gradio in it, so every screen can be tested as text. The most important rule in this file: everything that came from a web page or a model is passed through `escape()`, because a hostile page could otherwise inject a script into your result.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_view.py` with the result-screen tests. The imports list the functions of the next task too, so Step 3 will fail on an import until Task 5 is done. To keep this task green on its own, use the smaller import shown here and widen it in Task 5:

````python
import re

from models import Item, Result, Section
from view import render_result_html


def make_result(truncated=False, total=4):
    return Result(
        role="Teacher",
        source="example.com",
        title="Sample Page",
        sections=[
            Section("Key points", "grounded", [Item("Fact A", "quote a quote a"), Item("Fact B", "quote b quote b")]),
            Section("Discussion questions", "drafted", [Item("Why?", facts=["x"], flagged=True), Item("How?")]),
        ],
        confirmed=2,
        total=total,
        truncated=truncated,
    )


def test_result_has_a_numbered_reference_for_every_grounded_item():
    html = render_result_html(make_result())
    assert 'href="#ev-1"' in html and 'href="#ev-2"' in html
    assert 'id="ev-1"' in html and 'id="ev-2"' in html
    assert "ev-3" not in html


def test_evidence_panel_lists_the_quotes_in_order_with_a_text_label():
    html = render_result_html(make_result())
    panel = html[html.index("ptw-evidence") :]
    assert panel.index("quote a quote a") < panel.index("quote b quote b")
    assert panel.count("Found in page") == 2  # the state is written in words, not only in colour


def test_drafted_sections_are_labelled_and_flagged_in_words():
    html = render_result_html(make_result())
    assert "Draft" in html
    assert "uses a fact that was not confirmed" in html
    assert html.count("uses a fact that was not confirmed") == 1


def test_header_states_the_counts_and_how_many_claims_were_removed():
    html = render_result_html(make_result(total=4))
    assert "2 of 4 claims confirmed" in html
    assert "2 claims were removed" in html
    assert "removed" not in render_result_html(make_result(total=2))


def test_truncation_notice_only_appears_when_the_page_was_cut():
    assert "first part of the page" in render_result_html(make_result(truncated=True))
    assert "first part of the page" not in render_result_html(make_result(truncated=False))


def test_everything_that_came_from_the_page_or_the_model_is_escaped():
    hostile = '<script>alert(1)</script> "quoted" & <img src=x onerror=alert(2)>'
    result = Result(
        role="General",
        source=hostile,
        title=hostile,
        sections=[Section("Summary", "grounded", [Item(hostile, hostile)])],
        confirmed=1,
        total=1,
        truncated=False,
    )
    html = render_result_html(result)
    assert "<script" not in html and "<img" not in html
    assert "&lt;script&gt;" in html


def test_result_uses_semantic_landmarks():
    html = render_result_html(make_result())
    assert '<section class="ptw-result"' in html
    assert '<aside class="ptw-evidence"' in html
    assert "<ol" in html and "<h2" in html
````

- [ ] **Step 2: Run it and watch it fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_view.py`

Expected: FAIL, with `No module named 'view'`

- [ ] **Step 3: Write the implementation**

Create `view.py` with the module note, the imports and `render_result_html`. The later tasks add the other functions to the same file.

<details>
<summary>Reference implementation</summary>

````python
"""Pure functions that turn data into HTML strings. No Gradio here, so every screen can be tested as plain text.

Everything that comes from a web page or from a model goes through escape(). Never put such text into HTML without it.
"""
from html import escape

from models import Result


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
````

</details>

- [ ] **Step 4: Run the tests and watch them pass**

Run: `../../.venv/bin/python -m pytest -q tests/test_view.py`

Expected: PASS (7 passed in 0.01s)

- [ ] **Step 5: Commit (optional)**

You decide whether and how to commit. `AI-Infuse` is its own repository, so use whatever checks it uses. If you want a plain command, stage explicit paths and add no `Co-Authored-By` line:

````bash
cd ../.. && git add projects/02-website-summarizer/view.py projects/02-website-summarizer/tests/test_view.py && git commit -m "feat: render the two-column result with an evidence panel" && cd projects/02-website-summarizer
````

### Task 5: The other screens: empty, progress, error, hints, notes

**Files:**
- Modify: `tests/test_view.py`
- Modify: `view.py`

**Interfaces:**
- Consumes: `presets.PRESETS`, `view.render_result_html` from Task 4
- Produces: `render_empty_html() -> str`, `render_progress_html(step: str, source_kind: str = "link") -> str`, `render_error_html(message: str, hint: str | None = None) -> str`, `error_hint(message: str, source_kind: str) -> str | None`, `render_role_hint_html(role: str) -> str`, `provider_note_html(provider: str) -> str`

- [ ] **Step 1: Write the failing tests**

Replace the import lines at the top of `tests/test_view.py` with the full list:

````python
import re

from models import Item, Result, Section
from view import (
    error_hint,
    provider_note_html,
    render_empty_html,
    render_error_html,
    render_progress_html,
    render_result_html,
    render_role_hint_html,
)
````

Append:

````python
def test_empty_state_explains_the_three_steps():
    html = render_empty_html()
    assert "Pick your role" in html and "checked" in html.lower()


def test_progress_shows_every_step_with_a_word_for_its_state():
    html = render_progress_html("asking")
    assert html.count("Done") == 1 and html.count("Working") == 1 and html.count("Waiting") == 1
    assert 'aria-live="polite"' in html


def test_progress_for_pasted_text_has_no_fetching_step():
    html = render_progress_html("asking", source_kind="paste")
    assert "Fetching" not in html and html.count("Done") == 0


def test_error_panel_is_an_alert_and_escapes_the_message():
    html = render_error_html("the site said <b>no</b>", hint="try again")
    assert 'role="alert"' in html
    assert "&lt;b&gt;no&lt;/b&gt;" in html and "<b>" not in html
    assert "try again" in html


def test_error_panel_capitalises_and_ends_with_a_full_stop():
    html = render_error_html("the site returned status 403")
    assert "The site returned status 403." in html


def test_blocked_pages_suggest_pasting_the_text():
    hint = error_hint("the site returned status 403 (the site blocks automated access)", "link")
    assert "Paste text" in hint
    assert error_hint("the site returned status 403 (the site blocks automated access)", "paste") is None


def test_other_errors_get_a_specific_hint_or_none():
    assert "key" in error_hint("Groq rejected the API key, check the key and try again", "link")
    assert "minute" in error_hint("Groq says the rate limit was reached, wait a moment and try again", "link")
    assert error_hint("something unexpected", "link") is None


def test_role_hint_names_the_sections_and_marks_drafts():
    html = render_role_hint_html("teacher")
    assert "Key points" in html and "Discussion questions (draft)" in html
    assert "Key points (draft)" not in html


def test_provider_note_is_honest_about_what_was_tested():
    assert "tested" in provider_note_html("groq") and "not live-tested" not in provider_note_html("groq")
    assert "not live-tested" in provider_note_html("openai")
    assert "not live-tested" in provider_note_html("anthropic")
    assert re.search(r'href="https://console\.groq\.com', provider_note_html("groq"))
````

- [ ] **Step 2: Run it and watch it fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_view.py`

Expected: FAIL, with `cannot import name 'error_hint'`

- [ ] **Step 3: Write the implementation**

Replace the top of `view.py` (everything above `render_result_html`) with the block below, and add the new functions. The progress heading is "In progress" on purpose: a first draft used "Working on it", and the test `test_progress_shows_every_step_with_a_word_for_its_state` caught that the word "Working" then appeared twice.

````python
from html import escape

from models import Result
from presets import PRESETS
````

<details>
<summary>Reference implementation of the new functions (add them above `render_result_html`)</summary>

````python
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
        "<li>Paste a link, or paste the page text.</li>"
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
        return "Open the page in your browser, copy its text, and use the Paste text tab."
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
````

</details>

- [ ] **Step 4: Run the whole suite and watch it pass**

Run: `../../.venv/bin/python -m pytest -q`

Expected: PASS (95 passed, 2 skipped in 0.72s)

- [ ] **Step 5: Commit (optional)**

You decide whether and how to commit. `AI-Infuse` is its own repository, so use whatever checks it uses. If you want a plain command, stage explicit paths and add no `Co-Authored-By` line:

````bash
cd ../.. && git add projects/02-website-summarizer/view.py projects/02-website-summarizer/tests/test_view.py && git commit -m "feat: empty, progress and error screens with specific hints" && cd projects/02-website-summarizer
````

### Task 6: Download file and input checks

**Files:**
- Create: `tests/test_handlers.py`
- Create: `handlers.py`

**Interfaces:**
- Consumes: `render.result_to_markdown`, `view.render_error_html`, `view.error_hint`, `providers.PROVIDERS`
- Produces: `handlers.write_markdown(result: Result) -> str` (path of a `.md` file with a safe name); `handlers.generate(role, style, provider, api_key, model, source_kind, url, text, *, run=engine.run)`, a generator that yields `(result_html, download_button_update, markdown_text)`. In this task it only checks the input.

`handlers.py` is the function the Generate button calls. These first tests cover the checks that happen before any model call: a missing key, an empty link, empty pasted text. Failing early is also what protects your free quota.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_handlers.py`. `FakeRun` stands in for `engine.run`; it reports the steps like the real one and records what it was called with:

````python
from pathlib import Path

from handlers import generate, write_markdown
from models import Item, Result, Section
from render import result_to_markdown


KEY = "sk-secret-123"


def make_result(title="Sample Page"):
    return Result(
        role="General",
        source="example.com",
        title=title,
        sections=[Section("Summary", "grounded", [Item("Fact A", "quote a quote a")])],
        confirmed=1,
        total=1,
        truncated=False,
    )


class FakeRun:
    """Stands in for engine.run. Reports the steps like the real one and records the arguments."""

    def __init__(self, result=None, error=None, steps=("fetching", "asking", "checking")):
        self.result, self.error, self.steps, self.calls = result or make_result(), error, steps, []

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        for step in self.steps:
            kwargs["on_step"](step)
        if self.error is not None:
            raise self.error
        return self.result


def ask(fake, **overrides):
    args = dict(role="general", style="short", provider="groq", api_key=KEY, model="", source_kind="link", url="example.com", text="")
    args.update(overrides)
    return list(generate(*[args[k] for k in ("role", "style", "provider", "api_key", "model", "source_kind", "url", "text")], run=fake))


def test_write_markdown_saves_the_rendered_result():
    path = Path(write_markdown(make_result()))
    assert path.read_text(encoding="utf-8") == result_to_markdown(make_result())
    assert path.suffix == ".md"


def test_write_markdown_uses_a_safe_file_name_whatever_the_title_says():
    path = Path(write_markdown(make_result(title="../../etc/passwd <script> & more")))
    assert path.parent.name != ".." and "/" not in path.name and ".." not in path.name
    assert path.name.startswith("ai-cited-summarizer-") and path.exists()


def test_a_missing_key_shows_an_error_and_never_calls_the_engine():
    fake = FakeRun()
    out = ask(fake, api_key="   ")
    assert len(out) == 1 and "Enter your Groq API key" in out[0][0] and 'role="alert"' in out[0][0]
    assert fake.calls == []


def test_an_empty_link_and_empty_pasted_text_are_explained():
    fake = FakeRun()
    assert "Enter a page link" in ask(fake, url="  ")[0][0]
    assert "Paste the page text" in ask(fake, source_kind="paste", text="")[0][0]
    assert fake.calls == []
````

- [ ] **Step 2: Run it and watch it fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_handlers.py`

Expected: FAIL, with `No module named 'handlers'`

- [ ] **Step 3: Write the implementation**

<details>
<summary>Reference implementation</summary>

````python
"""The function the Generate button calls. It checks the input, runs the engine in a thread so progress can stream,
and turns every outcome into HTML. It never stores the API key and never shows raw exception text."""
import re
import tempfile
from pathlib import Path

import gradio as gr

from engine import run as engine_run
from models import Result
from providers import PROVIDERS
from render import result_to_markdown
from view import error_hint, render_error_html


def _download(path: str | None):
    return gr.update(value=path, interactive=path is not None)


def write_markdown(result: Result) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", result.title.lower()).strip("-")[:40] or "result"
    folder = Path(tempfile.mkdtemp(prefix="ai-cited-summarizer-"))
    path = folder / f"ai-cited-summarizer-{slug}.md"
    path.write_text(result_to_markdown(result), encoding="utf-8")
    return str(path)


def _error(message: str, source_kind: str, hint: str | None = None):
    return render_error_html(message, hint or error_hint(message, source_kind)), _download(None), ""


def generate(role, style, provider, api_key, model, source_kind, url, text, *, run=engine_run):
    """Generator for Gradio: yields (result_html, download_button_update, markdown_text)."""
    label = PROVIDERS.get(provider, {}).get("label", "provider")
    if not api_key or not api_key.strip():
        yield _error(f"Enter your {label} API key first.", source_kind)
        return
    if source_kind == "paste" and not (text or "").strip():
        yield _error("Paste the page text first.", source_kind)
        return
    if source_kind != "paste" and not (url or "").strip():
        yield _error("Enter a page link first.", source_kind)
        return
````

</details>

- [ ] **Step 4: Run the tests and watch them pass**

Run: `../../.venv/bin/python -m pytest -q tests/test_handlers.py`

Expected: PASS (4 passed in 1.60s)

- [ ] **Step 5: Commit (optional)**

You decide whether and how to commit. `AI-Infuse` is its own repository, so use whatever checks it uses. If you want a plain command, stage explicit paths and add no `Co-Authored-By` line:

````bash
cd ../.. && git add projects/02-website-summarizer/handlers.py projects/02-website-summarizer/tests/test_handlers.py && git commit -m "feat: markdown download file and input checks" && cd projects/02-website-summarizer
````

### Task 7: Streaming progress, results and errors

**Files:**
- Modify: `tests/test_handlers.py`
- Modify: `handlers.py`

**Interfaces:**
- Consumes: `engine.run(..., on_step=...)` from Task 3, `view.render_progress_html`, `view.render_result_html`
- Produces: `handlers.generate` now runs the engine in a worker thread, yields one progress screen per step, then the result or an error panel. Unexpected exceptions show a generic message and never their own text.

- [ ] **Step 1: Write the failing tests**

The last test below matters more than it looks. `FakeRun` accepts any keyword, so if the handler ever passed an argument the real `engine.run` does not have (a typo, a rename), every other test here would still pass and the first real click would fail. This test runs the handler against the real `engine.run`, with only the page and the model faked, so it costs no quota. Task 12 proves it bites.

Replace the import lines at the top of `tests/test_handlers.py` with:

````python
import functools
import json
from pathlib import Path

import pytest

import engine
from handlers import generate, write_markdown
from models import AppError, Item, Page, Result, Section
from render import result_to_markdown
````

Append:

````python
def test_progress_is_streamed_and_then_the_result():
    out = ask(FakeRun())
    assert len(out) == 4  # three progress screens, then the result
    assert "Working" in out[0][0] and "Fetching the page" in out[0][0]
    assert "claims confirmed" in out[-1][0]
    assert out[-1][2] == result_to_markdown(make_result())
    assert Path(out[-1][1]["value"]).exists() and out[-1][1]["interactive"] is True


def test_the_download_is_disabled_while_working():
    out = ask(FakeRun())
    assert out[0][1]["interactive"] is False


def test_link_mode_sends_the_url_and_paste_mode_sends_the_text():
    fake = FakeRun(steps=("asking", "checking"))
    ask(fake, source_kind="link", url="example.com", text="ignored")
    ask(fake, source_kind="paste", url="ignored.com", text="some page text")
    assert (fake.calls[0]["url"], fake.calls[0]["text"]) == ("example.com", None)
    assert (fake.calls[1]["url"], fake.calls[1]["text"]) == (None, "some page text")


def test_paste_mode_does_not_show_a_fetching_step():
    out = ask(FakeRun(steps=("asking", "checking")), source_kind="paste", text="some page text")
    assert all("Fetching" not in html for html, _, _ in out)


def test_style_is_sent_for_the_general_role_only_and_blank_model_becomes_none():
    fake = FakeRun()
    ask(fake, role="general", style="bullets", model="")
    ask(fake, role="teacher", style="bullets", model="  my-model ")
    assert fake.calls[0]["style"] == "bullets" and fake.calls[0]["model"] is None
    assert fake.calls[1]["style"] is None and fake.calls[1]["model"] == "my-model"


def test_an_engine_error_becomes_an_error_panel_with_a_hint():
    err = AppError("the site returned status 403 (the site blocks automated access)")
    out = ask(FakeRun(error=err, steps=("fetching",)))
    html = out[-1][0]
    assert 'role="alert"' in html and "status 403" in html and "Paste text" in html
    assert out[-1][1]["interactive"] is False


def test_an_unexpected_crash_shows_a_generic_message_and_never_the_key():
    out = ask(FakeRun(error=ValueError(f"boom {KEY}"), steps=()))
    html = out[-1][0]
    assert "Something went wrong" in html and KEY not in html and "boom" not in html


def test_an_unexpected_crash_logs_only_the_exception_type(caplog):
    with caplog.at_level("ERROR", logger="ai_cited_summarizer"):
        ask(FakeRun(error=ValueError(f"boom {KEY}"), steps=()))
    assert "ValueError" in caplog.text
    assert KEY not in caplog.text and "boom" not in caplog.text


def test_the_key_never_appears_in_anything_that_is_shown():
    out = ask(FakeRun())
    assert all(KEY not in html and KEY not in md for html, _, md in out)


def test_the_handler_and_the_real_engine_agree_on_every_argument():
    """FakeRun accepts any keyword, so only the real engine.run can catch a renamed or dropped argument."""
    text = "Python was first released on 20 February 1991 by Guido van Rossum."
    answer = json.dumps({"sections": [{"heading": "Summary", "items": [{"text": "Released in 1991", "quote": "first released on 20 February 1991", "facts": []}]}]})
    real_engine = functools.partial(
        engine.run,
        fetch=lambda url: Page(title="Sample Page", text=text, truncated=False),
        generator=lambda provider, api_key, system, user, model=None: answer,
    )
    out = ask(real_engine, style="bullets")
    assert "Working</span> Fetching the page" in out[0][0]  # the real engine's first step reaches the screen
    assert "1 of 1 claims confirmed" in out[-1][0] and "Released in 1991" in out[-1][0]
````

- [ ] **Step 2: Run it and watch it fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_handlers.py`

Expected: FAIL, with `FAILED tests/test_handlers.py::test_progress_is_streamed_and_then_the_result`

- [ ] **Step 3: Write the implementation**

Replace the import block at the top of `handlers.py` and the whole `generate` function. Why a thread: `engine.run` blocks, and the only way to show each step while it runs is to receive the steps on a queue in the main loop and `yield` a screen for each. The `except Exception` branch logs only the exception's type, because the text of an unexpected error could contain the key.

````python
import logging
import queue
import re
import tempfile
import threading
from pathlib import Path

import gradio as gr

from engine import run as engine_run
from models import AppError, Result
from providers import PROVIDERS
from render import result_to_markdown
from view import error_hint, render_error_html, render_progress_html, render_result_html

log = logging.getLogger("ai_cited_summarizer")
````

<details>
<summary>Reference implementation of `generate`</summary>

````python
def generate(role, style, provider, api_key, model, source_kind, url, text, *, run=engine_run):
    """Generator for Gradio: yields (result_html, download_button_update, markdown_text)."""
    label = PROVIDERS.get(provider, {}).get("label", "provider")
    if not api_key or not api_key.strip():
        yield _error(f"Enter your {label} API key first.", source_kind)
        return
    if source_kind == "paste" and not (text or "").strip():
        yield _error("Paste the page text first.", source_kind)
        return
    if source_kind != "paste" and not (url or "").strip():
        yield _error("Enter a page link first.", source_kind)
        return

    steps: queue.Queue = queue.Queue()
    outcome: dict = {}

    def work():
        try:
            outcome["result"] = run(
                role=role,
                provider=provider,
                api_key=api_key,
                url=url if source_kind != "paste" else None,
                text=text if source_kind == "paste" else None,
                model=(model or "").strip() or None,
                style=style if role == "general" else None,
                on_step=steps.put,
            )
        except AppError as e:
            outcome["error"] = str(e)
        except Exception as e:  # never show the text of an unexpected error: it could contain the key
            log.error("unexpected %s in generate", type(e).__name__)
            outcome["crash"] = True
        finally:
            steps.put(None)

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    while (step := steps.get()) is not None:
        yield render_progress_html(step, source_kind), _download(None), ""
    thread.join()

    if "result" in outcome:
        result = outcome["result"]
        yield render_result_html(result), _download(write_markdown(result)), result_to_markdown(result)
    elif "error" in outcome:
        yield _error(outcome["error"], source_kind)
    else:
        yield _error("Something went wrong. Please try again.", source_kind, hint="If it keeps happening, try a different page.")
````

</details>

- [ ] **Step 4: Run the tests and watch them pass**

Run: `../../.venv/bin/python -m pytest -q tests/test_handlers.py`

Expected: PASS (14 passed in 1.45s)

- [ ] **Step 5: Run the whole suite**

Run: `../../.venv/bin/python -m pytest -q`

Expected: PASS (109 passed, 2 skipped in 1.47s)

- [ ] **Step 6: Commit (optional)**

You decide whether and how to commit. `AI-Infuse` is its own repository, so use whatever checks it uses. If you want a plain command, stage explicit paths and add no `Co-Authored-By` line:

````bash
cd ../.. && git add projects/02-website-summarizer/handlers.py projects/02-website-summarizer/tests/test_handlers.py && git commit -m "feat: stream progress and show results and errors" && cd projects/02-website-summarizer
````

### Task 8: The Studio theme and CSS

**Files:**
- Create: `tests/test_theme.py`
- Create: `theme.py`

**Interfaces:**
- Consumes: `tokens.TOKENS`
- Produces: `theme.build_theme() -> gr.themes.Base`, `theme.CSS: str`, `theme.HEAD: str`, `theme.JS: str` (all four are passed to `launch()` in Gradio 6, not to `gr.Blocks`)

In Gradio 6 the theme and CSS belong to `launch()`. Many tutorials still show them on `gr.Blocks(...)`, which no longer accepts them. This was checked against the Gradio 6.32 migration guide and the installed 6.34 signatures.

- [ ] **Step 1: Write the failing tests**

These check structure, not beauty: every token is a CSS variable, no raw colour sneaks in outside the tokens, keyboard focus is visible, there is a phone layout and a reduced-motion rule, and the page stays light on a dark system. How it looks is checked in Task 11.

Create `tests/test_theme.py`:

````python
import re

from theme import CSS, HEAD, JS, build_theme
from tokens import TOKENS


def test_css_defines_every_token_as_a_variable():
    for name, value in TOKENS.items():
        assert f"--ptw-{name.replace('_', '-')}: {value};" in CSS


def test_css_uses_colours_only_through_the_token_variables():
    body = CSS.split("}", 1)[1]  # everything after the :root block that defines the tokens
    assert not re.findall(r"#[0-9a-fA-F]{3,6}\b", body)


def test_keyboard_focus_is_clearly_visible():
    assert ":focus-visible" in CSS and "outline: 3px solid var(--ptw-accent)" in CSS


def test_there_is_a_phone_layout_and_a_reduced_motion_rule():
    assert "@media (max-width: 760px)" in CSS and "grid-template-columns: minmax(0, 1fr)" in CSS
    assert "@media (prefers-reduced-motion: reduce)" in CSS


def test_the_two_column_result_collapses_to_one_column():
    assert "grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr)" in CSS


def test_the_theme_stays_light_on_a_dark_system():
    theme = build_theme()
    assert theme.body_background_fill == TOKENS["page"]
    assert theme.body_background_fill_dark == TOKENS["page"]
    assert theme.body_text_color_dark == TOKENS["text"]
    assert theme.button_primary_background_fill_dark == TOKENS["accent"]


def test_the_accent_is_the_primary_colour_so_no_default_blue_is_left():
    theme = build_theme()
    assert theme.primary_500 == TOKENS["accent"]


def test_fonts_are_loaded_with_a_system_fallback_in_the_css():
    assert "fonts.googleapis.com" in HEAD and "Source+Serif+4" in HEAD
    assert "Georgia" in CSS


def test_placeholder_text_uses_the_readable_muted_colour():
    assert re.search(r"::placeholder \{[^}]*color: var\(--ptw-muted\);[^}]*opacity: 1;", CSS)


def test_small_controls_get_a_bigger_target():
    assert re.search(r'\[role="tab"\] \{[^}]*min-height: 44px', CSS)
    assert re.search(r"#copy-box button \{[^}]*min-height: 44px", CSS)
    assert re.search(r"\.ptw-main sup a \{[^}]*padding: 6px 10px", CSS)


def test_text_boxes_show_a_focus_ring_when_they_have_focus():
    assert re.search(r"#api-key:focus-within[^{]*\{[^}]*outline: 3px solid var\(--ptw-accent\)", CSS)


def test_the_radio_groups_are_given_a_name_for_screen_readers():
    assert "MutationObserver" in JS
    assert "'#roles', 'Your role'" in JS and "'#style', 'Summary style'" in JS
````

- [ ] **Step 2: Run it and watch it fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_theme.py`

Expected: FAIL, with `No module named 'theme'`

- [ ] **Step 3: Write the implementation**

Notes on choices you will see in the CSS, each found by looking at screenshots during planning:

- `.form { background: transparent !important }`: Gradio paints its own grey (`#e7e5e4`) behind groups of fields, which clashed with the cream page.
- `.html-container { padding: 0 !important }`: Gradio pads every HTML block by `10px 12px`, which pushed the result card away from the form cards.
- Text boxes get the stronger `border_control` colour. The faint card border fails the 3:1 rule for the edge of a control.
- The accent is the theme's primary colour (`ACCENT_HUE`), so tabs, radio dots and links do not fall back to Gradio's default blue.
- Role tiles use the radio's own `label` and `.selected` class and hide the round input, so the keyboard and screen readers still work.
- Found by an accessibility audit of the running page, then fixed with a test first: the placeholder text was `#a8a29e` on cream (about 2.4:1), so it now uses the muted token; the three text boxes showed no focus ring, so they get the same ring as the other controls; the tabs were 32px and the copy toggle 20px tall, so both are 44px; the numbered evidence links were 8x13px, so they have a 24px hit area (note that Gradio sets `line-height: 0` on superscripts, and an earlier rule with `padding: 0 2px` was overriding the new padding, which is why the link measured 8x0 until the two rules were merged).
- Gradio draws the role and style options as a `fieldset` with no legend, so a screen reader hears a group with no name. `JS` adds an `aria-label` to each group and keeps doing it, because Gradio redraws the page as it updates. It is passed to `launch(js=...)` in Task 10.

<details>
<summary>Reference implementation</summary>

````python
"""The Studio style: cream paper, serif headings, one terracotta accent. Colours come only from tokens.py."""
import gradio as gr

from tokens import TOKENS as T

HEAD = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Source+Serif+4:wght@600;700&display=swap">'
)


ACCENT_HUE = gr.themes.Color(
    c50="#fff4ec", c100="#ffe6d5", c200="#fecba8", c300="#fda775", c400="#f27b3d",
    c500=T["accent"], c600=T["accent"], c700=T["accent_hover"], c800="#7c2d12", c900="#5f2410", c950="#431407",
    name="accent",
)


# Gradio draws the role and style options as a fieldset with no legend, so a screen reader hears a group with no name.
# This gives each group an aria-label, and keeps doing it because Gradio redraws the page as it updates.
JS = """() => {
  const name = (selector, text) => { const el = document.querySelector(selector); if (el && !el.getAttribute('aria-label')) el.setAttribute('aria-label', text); };
  const apply = () => { name('#roles', 'Your role'); name('#style', 'Summary style'); };
  new MutationObserver(apply).observe(document.body, {childList: true, subtree: true});
  apply();
}"""


def build_theme() -> gr.themes.Base:
    """Studio is a light style. The dark variants are set to the same colours so the page stays light on a dark system."""
    colours = {
        "body_background_fill": T["page"],
        "background_fill_primary": T["surface"],
        "background_fill_secondary": T["page"],
        "body_text_color": T["text"],
        "body_text_color_subdued": T["muted"],
        "block_background_fill": T["surface"],
        "block_border_color": T["border_soft"],
        "block_label_text_color": T["muted"],
        "block_title_text_color": T["text"],
        "input_background_fill": T["surface"],
        "input_border_color": T["border_control"],
        "input_border_color_focus": T["accent"],
        "button_primary_background_fill": T["accent"],
        "button_primary_background_fill_hover": T["accent_hover"],
        "button_primary_text_color": T["on_accent"],
        "button_primary_border_color": T["accent"],
        "button_secondary_background_fill": T["surface"],
        "button_secondary_text_color": T["text"],
        "button_secondary_border_color": T["border_control"],
        "link_text_color": T["accent"],
    }
    settings = {**colours, **{f"{name}_dark": value for name, value in colours.items()}}
    return gr.themes.Base(primary_hue=ACCENT_HUE, neutral_hue=gr.themes.colors.stone, font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"]).set(**settings)


_VARIABLES = ":root {" + "".join(f"--ptw-{name.replace('_', '-')}: {value};" for name, value in T.items()) + "}"

CSS = _VARIABLES + """
:root { --ptw-serif: "Source Serif 4", Georgia, "Times New Roman", serif; }
/* Gradio pads every html block; the cards supply their own padding */
.html-container { padding: 0 !important; }
.gradio-container { max-width: 960px !important; margin: 0 auto !important; font-size: 16px; line-height: 1.6; }
footer { display: none !important; }

/* header */
.ptw-header { padding: 24px 0 8px; }
.ptw-brand { font-family: var(--ptw-serif); font-weight: 700; font-size: 30px; letter-spacing: -0.01em; color: var(--ptw-text); }
.ptw-tagline { margin: 4px 0 0; color: var(--ptw-muted); }

/* cards */
#ptw-setup { background: var(--ptw-surface); border: 1px solid var(--ptw-border-soft); border-radius: 14px; padding: 16px; gap: 12px; }
/* Gradio paints its own grey behind groups of fields; keep the cream style instead */
.form { background: transparent !important; border: none !important; box-shadow: none !important; gap: 12px !important; }

/* every text control gets a visible edge (3:1), not the faint card edge */
#provider, #api-key, #model, #url, #page-text, #markdown { border: 1px solid var(--ptw-border-control) !important; border-radius: 10px !important; background: var(--ptw-surface); }

/* role tiles */
#roles, #style { border: 1px solid var(--ptw-border-soft) !important; border-radius: 14px !important; padding: 12px 16px; }
#roles .wrap { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
#roles label, #style label { position: relative; display: flex; align-items: center; justify-content: center; min-height: 48px; padding: 10px 14px; border: 1px solid var(--ptw-border-control); border-radius: 10px; background: var(--ptw-surface); color: var(--ptw-text); font-weight: 500; cursor: pointer; transition: background 120ms ease, color 120ms ease; }
#roles label:hover, #style label:hover { border-color: var(--ptw-accent); }
#roles label.selected, #style label.selected { background: var(--ptw-accent); border-color: var(--ptw-accent); color: var(--ptw-on-accent); }
#roles input[type="radio"], #style input[type="radio"] { position: absolute; opacity: 0; inset: 0; width: 100%; height: 100%; cursor: pointer; }
#style .wrap { display: flex; flex-wrap: wrap; gap: 10px; }
#style label { min-height: 40px; border-radius: 999px; padding: 6px 18px; }

/* Gradio's default placeholder colour is too pale to read (about 2.4:1) */
::placeholder { color: var(--ptw-muted); opacity: 1; }

/* controls that are small by default get a bigger target */
[role="tab"] { min-height: 44px; }
#copy-box button { min-height: 44px; }
.ptw-brand { margin: 0; }

/* text boxes show the same focus ring as the other controls */
#provider:focus-within, #api-key:focus-within, #model:focus-within, #url:focus-within, #page-text:focus-within, #markdown:focus-within { outline: 3px solid var(--ptw-accent); outline-offset: 2px; }

/* focus */
:focus-visible, #roles label:focus-within, #style label:focus-within { outline: 3px solid var(--ptw-accent); outline-offset: 2px; }

/* primary button */
#download { min-height: 44px; border: 1px solid var(--ptw-border-control); border-radius: 10px; }
#download[disabled] { opacity: 0.6; }
#generate { min-height: 52px; border-radius: 10px; font-size: 17px; font-weight: 600; }

/* notes */
.ptw-note, .ptw-role-hint, .ptw-meta, .ptw-footer p { color: var(--ptw-muted); font-size: 14px; margin: 6px 0; }
.ptw-role-hint strong { color: var(--ptw-text); }
.ptw-footer { margin-top: 24px; padding-top: 12px; border-top: 1px solid var(--ptw-border-soft); }
a { color: var(--ptw-accent); }

/* empty, progress, error */
.ptw-empty, .ptw-progress, .ptw-error, .ptw-result { background: var(--ptw-surface); border: 1px solid var(--ptw-border-soft); border-radius: 14px; padding: 24px; }
.ptw-empty h2, .ptw-progress h2, .ptw-error h2, .ptw-result h2 { font-family: var(--ptw-serif); font-size: 22px; margin: 0 0 8px; }
.ptw-empty ol { margin: 0; padding-left: 20px; }
.ptw-progress ol { list-style: none; margin: 0; padding: 0; }
.ptw-step { padding: 6px 0; }
.ptw-step-state { display: inline-block; min-width: 72px; font-size: 12px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: var(--ptw-muted); }
.ptw-step-working { font-weight: 600; }
.ptw-step-working .ptw-step-state { color: var(--ptw-accent); }
.ptw-error { background: var(--ptw-error-bg); color: var(--ptw-error-text); border-color: var(--ptw-error-text); border-left-width: 4px; }
.ptw-error h2, .ptw-error p { color: var(--ptw-error-text); }
.ptw-hint { font-weight: 500; }

/* result: two columns */
.ptw-grid { display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr); gap: 24px; margin-top: 16px; }
.ptw-main h3 { font-family: var(--ptw-serif); font-size: 18px; margin: 18px 0 6px; }
.ptw-main h3:first-child { margin-top: 0; }
.ptw-main ul { margin: 0; padding-left: 20px; }
.ptw-main li { margin: 6px 0; }
/* Gradio gives superscripts line-height 0; the padding and negative margin make a 24px target without moving the text */
.ptw-main sup a { font-weight: 600; text-decoration: none; display: inline-block; line-height: 1.6; padding: 6px 10px; margin: -6px -10px; }
.ptw-score { font-weight: 600; margin: 8px 0 0; }
.ptw-evidence { background: var(--ptw-page); border: 1px solid var(--ptw-border-soft); border-radius: 10px; padding: 16px; font-size: 14px; align-self: start; }
.ptw-evidence h3 { font-size: 12px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ptw-muted); margin: 0 0 8px; }
.ptw-evidence ol { margin: 0; padding-left: 20px; }
.ptw-evidence li { margin: 0 0 12px; }
.ptw-evidence li:target { outline: 2px solid var(--ptw-accent); outline-offset: 4px; }
.ptw-evidence q { quotes: "\\201C" "\\201D"; }
.ptw-chip { display: inline-block; padding: 1px 8px; border-radius: 999px; font-size: 12px; font-weight: 600; white-space: nowrap; }
.ptw-chip-ok { background: var(--ptw-verified-bg); color: var(--ptw-verified-text); }
.ptw-chip-warn { background: var(--ptw-warning-bg); color: var(--ptw-warning-text); }
.ptw-draft { font-family: Inter, system-ui, sans-serif; font-size: 12px; font-weight: 600; padding: 1px 8px; border-radius: 999px; background: var(--ptw-warning-bg); color: var(--ptw-warning-text); vertical-align: middle; }

@media (max-width: 760px) {
  .ptw-grid { grid-template-columns: minmax(0, 1fr); }
  #roles .wrap { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .ptw-brand { font-size: 26px; }
}
@media (prefers-reduced-motion: reduce) {
  * { transition: none !important; animation: none !important; }
}
"""
````

</details>

- [ ] **Step 4: Run the tests and watch them pass**

Run: `../../.venv/bin/python -m pytest -q tests/test_theme.py`

Expected: PASS (12 passed in 0.80s)

- [ ] **Step 5: Commit (optional)**

You decide whether and how to commit. `AI-Infuse` is its own repository, so use whatever checks it uses. If you want a plain command, stage explicit paths and add no `Co-Authored-By` line:

````bash
cd ../.. && git add projects/02-website-summarizer/theme.py projects/02-website-summarizer/tests/test_theme.py && git commit -m "feat: Studio theme and CSS built from the design tokens" && cd projects/02-website-summarizer
````

### Task 9: The page layout

**Files:**
- Create: `tests/test_ui.py`
- Create: `ui.py`

**Interfaces:**
- Consumes: `handlers.generate`, `view.*`, `presets.PRESETS`, `providers.PROVIDERS`
- Produces: `ui.build_app(run=engine.run, initial_html: str | None = None) -> gr.Blocks`; `ui.FOOTER_HTML`. The Generate event is named `generate`, and the button is the only event with an API name.

`run` is a parameter so tests and the preview tool can swap in a fake engine. `initial_html` lets the preview tool photograph each screen without clicking.

- [ ] **Step 1: Write the failing tests**

These read Gradio's own description of the page (`demo.get_config_file()`) and check the things that matter: the key box is a password field, there is one tile per role, three providers, both tabs, no flag button, analytics off.

Create `tests/test_ui.py`:

````python
from presets import PRESETS
from ui import FOOTER_HTML, HEADER_HTML, build_app
from view import render_empty_html


def components_by_id(demo):
    config = demo.get_config_file()
    return {c["props"]["elem_id"]: c for c in config["components"] if c["props"].get("elem_id")}


def test_the_key_box_is_a_password_field_with_a_label():
    key = components_by_id(build_app())["api-key"]
    assert key["props"]["type"] == "password" and key["props"]["label"] == "API key"


def test_there_is_one_tile_per_role_in_order_and_general_is_selected():
    roles = components_by_id(build_app())["roles"]["props"]
    assert [label for label, _ in roles["choices"]] == [p.label for p in PRESETS.values()]
    assert [value for _, value in roles["choices"]] == list(PRESETS)
    assert roles["value"] == "general"


def test_the_three_providers_are_offered_with_groq_first():
    provider = components_by_id(build_app())["provider"]["props"]
    assert [value for _, value in provider["choices"]] == ["groq", "openai", "anthropic"]
    assert provider["value"] == "groq"


def test_there_are_link_and_paste_tabs():
    config = build_app().get_config_file()
    labels = [c["props"]["label"] for c in config["components"] if c["type"] == "tabitem"]
    assert labels == ["Link", "Paste text"]


def test_generate_is_the_primary_button_and_download_starts_disabled():
    parts = components_by_id(build_app())
    assert parts["generate"]["props"]["variant"] == "primary"
    assert parts["download"]["props"]["interactive"] is False


def test_the_page_starts_with_the_empty_state():
    assert components_by_id(build_app())["result"]["props"]["value"] == render_empty_html()


def test_the_page_can_start_with_another_screen_for_previews():
    assert components_by_id(build_app(initial_html="<p>hi</p>"))["result"]["props"]["value"] == "<p>hi</p>"


def test_analytics_are_off_and_there_is_no_flag_button():
    demo = build_app()
    config = demo.get_config_file()
    assert config.get("analytics_enabled") is False
    assert not any("flag" in str(c["props"].get("value", "")).lower() for c in config["components"])


def test_the_footer_states_the_privacy_and_accuracy_limits():
    assert "not saved" in FOOTER_HTML and "misread a quote" in FOOTER_HTML


def test_the_brand_is_the_one_top_level_heading():
    assert HEADER_HTML.count("<h1") == 1 and "AI Cited Summarizer" in HEADER_HTML.split("</h1>")[0]
````

- [ ] **Step 2: Run it and watch it fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_ui.py`

Expected: FAIL, with `No module named 'ui'`

- [ ] **Step 3: Write the implementation**

<details>
<summary>Reference implementation</summary>

````python
"""The page layout and the wiring between the controls. All text shown to the user comes from view.py."""
import gradio as gr

from engine import run as engine_run
from handlers import generate
from presets import PRESETS
from providers import PROVIDERS
from view import provider_note_html, render_empty_html, render_role_hint_html

HEADER_HTML = (
    '<header class="ptw-header">'
    '<h1 class="ptw-brand">AI Cited Summarizer</h1>'
    '<p class="ptw-tagline">Turn any web page into work you can use, with every fact checked against the page.</p>'
    "</header>"
)

FOOTER_HTML = (
    '<footer class="ptw-footer">'
    "<p>Your key is used for one request and is not saved. The page text and your key go only to the provider you choose.</p>"
    "<p>Every fact is checked against a quote on the page, but the model can still misread a quote. Read the evidence before you rely on a result.</p>"
    "</footer>"
)

STYLE_CHOICES = [("Short", "short"), ("Detailed", "detailed"), ("Bullets", "bullets")]


def build_app(run=engine_run, initial_html: str | None = None) -> gr.Blocks:
    def stream(*args):
        yield from generate(*args, run=run)

    with gr.Blocks(title="AI Cited Summarizer", analytics_enabled=False) as demo:
        gr.HTML(HEADER_HTML, elem_id="ptw-header", padding=False)

        with gr.Column(elem_id="ptw-setup"):
            with gr.Row():
                provider = gr.Dropdown(
                    choices=[(config["label"], key) for key, config in PROVIDERS.items()],
                    value="groq",
                    label="Provider",
                    interactive=True,
                    elem_id="provider",
                )
                api_key = gr.Textbox(
                    label="API key",
                    type="password",
                    placeholder="Paste your key. Used for this request only.",
                    elem_id="api-key",
                )
            model = gr.Textbox(label="Model (optional)", placeholder="Leave blank to use the default", elem_id="model")
            provider_note = gr.HTML(provider_note_html("groq"), elem_id="provider-note", padding=False)

        role = gr.Radio(
            choices=[(preset.label, preset.id) for preset in PRESETS.values()],
            value="general",
            label="Your role",
            elem_id="roles",
        )
        role_hint = gr.HTML(render_role_hint_html("general"), elem_id="role-hint", padding=False)
        style = gr.Radio(choices=STYLE_CHOICES, value="short", label="Summary style", elem_id="style")

        source_kind = gr.State("link")
        with gr.Tabs(elem_id="source-tabs"):
            with gr.Tab("Link", id="link") as link_tab:
                url = gr.Textbox(label="Page link", placeholder="https://example.com/article", elem_id="url")
            with gr.Tab("Paste text", id="paste") as paste_tab:
                text = gr.Textbox(
                    label="Page text",
                    lines=8,
                    placeholder="Open the page in your browser, copy its text, and paste it here.",
                    elem_id="page-text",
                )

        generate_button = gr.Button("Generate", variant="primary", elem_id="generate")
        result = gr.HTML(initial_html or render_empty_html(), elem_id="result", padding=False)
        download = gr.DownloadButton("Download as .md", interactive=False, elem_id="download")
        with gr.Accordion("Copy as markdown", open=False, elem_id="copy-box"):
            markdown = gr.Textbox(label="Markdown", buttons=["copy"], interactive=False, lines=8, elem_id="markdown")
        gr.HTML(FOOTER_HTML, elem_id="ptw-footer", padding=False)

        provider.change(lambda p: provider_note_html(p), provider, provider_note, api_name=False)
        role.change(
            lambda r: (render_role_hint_html(r), gr.update(visible=(r == "general"))),
            role,
            [role_hint, style],
            api_name=False,
        )
        link_tab.select(lambda: "link", None, source_kind, api_name=False)
        paste_tab.select(lambda: "paste", None, source_kind, api_name=False)
        generate_button.click(
            stream,
            [role, style, provider, api_key, model, source_kind, url, text],
            [result, download, markdown],
            api_name="generate",
            show_progress="hidden",
        )
    return demo
````

</details>

- [ ] **Step 4: Run the tests and watch them pass**

Run: `../../.venv/bin/python -m pytest -q tests/test_ui.py`

Expected: PASS (10 passed in 1.83s)

- [ ] **Step 5: Commit (optional)**

You decide whether and how to commit. `AI-Infuse` is its own repository, so use whatever checks it uses. If you want a plain command, stage explicit paths and add no `Co-Authored-By` line:

````bash
cd ../.. && git add projects/02-website-summarizer/ui.py projects/02-website-summarizer/tests/test_ui.py && git commit -m "feat: page layout with provider, key, role tiles, tabs and result" && cd projects/02-website-summarizer
````

### Task 10: The app entry point and an end-to-end test

**Files:**
- Create: `tests/test_app_e2e.py`
- Replace: `app.py`

**Interfaces:**
- Consumes: `ui.build_app`, `theme.build_theme`, `theme.CSS`, `theme.HEAD`
- Produces: `app.launch_kwargs() -> dict`, `app.main() -> None`. Running `app.py` starts AI Cited Summarizer.

This is the test that matters most. It starts the real app in this process, calls it the way a browser does (with Gradio's own client), and checks what comes back, including that the key appears nowhere: not in the page, the config, the download file, or the logs. Only the engine is faked, so no key and no network are needed.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_app_e2e.py`:

````python
"""Start the real app in this process, call it the way a browser does, and check what comes back."""
import json
from pathlib import Path

import pytest
from gradio_client import Client

from app import launch_kwargs
from models import AppError, Item, Result, Section
from ui import build_app

KEY = "sk-secret-123"


def sample_result():
    return Result(
        role="General",
        source="example.com",
        title="Sample Page",
        sections=[Section("Summary", "grounded", [Item("Fact A", "quote a quote a")])],
        confirmed=1,
        total=1,
        truncated=False,
    )


@pytest.fixture
def start():
    servers = []

    def _start(run):
        demo = build_app(run=run)
        _, url, _ = demo.launch(prevent_thread_lock=True, quiet=True, **launch_kwargs())
        servers.append(demo)
        return demo, Client(url, verbose=False)

    yield _start
    for demo in servers:
        demo.close()


def ok_run(**kwargs):
    for step in ("fetching", "asking", "checking"):
        kwargs["on_step"](step)
    return sample_result()


def call(client, key=KEY, source_kind="link", url="example.com", text=""):
    return client.predict("general", "short", "groq", key, "", source_kind, url, text, api_name="/generate")


def test_a_request_returns_the_two_column_result_and_a_download_file(start):
    _, client = start(ok_run)
    html, download, markdown = call(client)
    assert 'class="ptw-result"' in html and 'class="ptw-evidence"' in html and "1 of 1 claims confirmed" in html
    assert Path(download["value"]).read_text(encoding="utf-8") == markdown
    assert markdown.startswith("# Sample Page")


def test_an_engine_error_comes_back_as_an_alert_with_a_hint(start):
    def blocked(**kwargs):
        raise AppError("the site returned status 403 (the site blocks automated access)")

    _, client = start(blocked)
    html, download, markdown = call(client)
    assert 'role="alert"' in html and "Paste text" in html and markdown == ""


def test_a_missing_key_is_caught_before_the_engine_runs(start):
    def must_not_run(**kwargs):
        raise AssertionError("engine was called")

    _, client = start(must_not_run)
    html, _, _ = call(client, key="")
    assert "Enter your Groq API key" in html


def test_the_key_is_never_in_the_page_config_the_logs_or_the_answer(start, capfd):
    demo, client = start(ok_run)
    html, download, markdown = call(client)
    logs = capfd.readouterr()
    assert KEY not in html and KEY not in markdown and KEY not in json.dumps(demo.get_config_file(), default=str)
    assert KEY not in logs.out and KEY not in logs.err
    assert KEY not in Path(download["value"]).read_text(encoding="utf-8")


def test_launch_settings_turn_off_the_api_footer_and_apply_the_studio_theme():
    settings = launch_kwargs()
    assert settings["footer_links"] == [] and settings["show_error"] is False
    assert {"theme", "css", "head", "js"} <= set(settings)
````

- [ ] **Step 2: Run it and watch it fail**

Run: `../../.venv/bin/python -m pytest -q tests/test_app_e2e.py`

Expected: FAIL, with `cannot import name 'launch_kwargs'`

- [ ] **Step 3: Replace `app.py`**

The earlier `app.py` was the simple first version from the summarizer steps. It is not in git, so keep a copy if you want it. Replace the whole file:

<details>
<summary>Reference implementation</summary>

````python
"""Start AI Cited Summarizer: ../../.venv/bin/python app.py"""
from theme import CSS, HEAD, JS, build_theme
from ui import build_app


def launch_kwargs() -> dict:
    return {"theme": build_theme(), "css": CSS, "head": HEAD, "js": JS, "footer_links": [], "show_error": False}


def main() -> None:
    build_app().launch(**launch_kwargs())


if __name__ == "__main__":
    main()
````

</details>

- [ ] **Step 4: Run the tests and watch them pass**

Run: `../../.venv/bin/python -m pytest -q tests/test_app_e2e.py`

Expected: PASS (5 passed, 8 warnings in 3.15s)

- [ ] **Step 5: Run the whole suite**

Run: `../../.venv/bin/python -m pytest -q`

Expected: PASS (136 passed, 2 skipped, 8 warnings in 3.46s)

- [ ] **Step 6: Commit (optional)**

You decide whether and how to commit. `AI-Infuse` is its own repository, so use whatever checks it uses. If you want a plain command, stage explicit paths and add no `Co-Authored-By` line:

````bash
cd ../.. && git add projects/02-website-summarizer/app.py projects/02-website-summarizer/tests/test_app_e2e.py && git commit -m "feat: start the new UI and test it end to end" && cd projects/02-website-summarizer
````

### Task 11: Look at it: screenshots, a click-through and an accessibility review

**Files:**
- Create: `dev/cdp.py`, `dev/preview.py`, `dev/browser_check.py`, `dev/shoot.sh`
- Modify: `../../.gitignore`

**Interfaces:**
- Consumes: `ui.build_app`, `theme.*`
- Produces: Dev tools only (not part of the app) and a checklist. This is where the visual side is judged, because no unit test can say whether it looks professional.

Everything here was done once during planning, and the CSS in Task 8 is the result. You repeat it so you see it yourself, and so any later style change gets the same check.

- [ ] **Step 1: Install the one dev-only dependency and ignore the screenshots**

````bash
uv pip install --python ../../.venv/bin/python websockets
printf 'dev/shots/\n' >> ../../.gitignore
````

`websockets` is only for `dev/cdp.py`. Do not add it to `requirements.txt`. The scripts use the macOS path of Google Chrome; on Ubuntu change `CHROME` in `dev/cdp.py`.

- [ ] **Step 2: Create the dev tools**

Create these four files. `preview.py` shows each screen with invented sample data (its header says so, and that text must never appear in the README as a real result). `cdp.py` drives headless Chrome over its DevTools protocol, which gives a true phone width; plain `--window-size` cannot go below about 500px and gives a misleading cut-off page.

`dev/cdp.py`:

````python
"""Tiny Chrome DevTools Protocol helper for visual checks. Dev tool only, not part of the app."""
import base64, json, subprocess, sys, time, urllib.request
from websockets.sync.client import connect

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


class Browser:
    def __init__(self, port=9333):
        self.proc = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", f"--remote-debugging-port={port}", "--hide-scrollbars", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(40):
            try:
                tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json"))
                page = [t for t in tabs if t["type"] == "page"][0]
                break
            except Exception:
                time.sleep(0.25)
        self.ws = connect(page["webSocketDebuggerUrl"], max_size=None)
        self.n = 0

    def call(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.n:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg["result"]

    def open(self, url, width=1280, height=900, mobile=False, wait=5):
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=mobile)
        self.call("Page.navigate", url=url)
        time.sleep(wait)

    def js(self, expression):
        r = self.call("Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True)
        return r["result"].get("value")

    def shot(self, path):
        h = self.js("Math.max(document.documentElement.scrollHeight, document.body.scrollHeight)")
        w = self.js("document.documentElement.clientWidth")
        data = self.call("Page.captureScreenshot", format="png", captureBeyondViewport=True, clip={"x": 0, "y": 0, "width": w, "height": h, "scale": 1})["data"]
        open(path, "wb").write(base64.b64decode(data))

    def close(self):
        self.proc.terminate()
````

`dev/preview.py`:

````python
"""Developer tool: show one screen state with SAMPLE data, so it can be photographed. Not part of the app.

    ../../.venv/bin/python dev/preview.py result 7871     (states: empty, progress, result, error, live)

The sample text below is invented for layout checks. It is not model output and must never appear in the README as a real result.
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from models import Item, Result, Section
from app import launch_kwargs
from ui import build_app
from view import render_empty_html, render_error_html, render_progress_html, render_result_html

SAMPLE = Result(
    role="Teacher",
    source="example.com/article",
    title="Sample page title for a layout check",
    sections=[
        Section("Key points", "grounded", [
            Item("A first sample key point, written in plain sentences.", "an exact quote that supports the first sample point"),
            Item("A second sample key point with a figure of 20 in it.", "a second exact quote that mentions the figure 20"),
            Item("A third sample point.", "the third supporting quote from the page"),
        ]),
        Section("Vocabulary", "grounded", [Item("Sample term: a short meaning taken from the page.", "sample term is described here on the page")]),
        Section("Discussion questions", "drafted", [
            Item("Why might this sample matter to a class?", facts=["an exact quote that supports the first sample point"], flagged=False),
            Item("What would you check before relying on it?", facts=["a quote that was not confirmed"], flagged=True),
        ]),
    ],
    confirmed=4,
    total=6,
    truncated=True,
)

STATES = {
    "empty": render_empty_html(),
    "progress": render_progress_html("asking"),
    "result": render_result_html(SAMPLE),
    "error": render_error_html("the site returned status 403 (the site blocks automated access)", "Open the page in your browser, copy its text, and use the Paste text tab."),
}

def slow_fake_run(**kwargs):
    """Pretends to be the engine, with pauses so the progress screens can be seen. Returns the SAMPLE result."""
    for step in ("fetching", "asking", "checking"):
        if step == "fetching" and not kwargs.get("url"):
            continue
        kwargs["on_step"](step)
        time.sleep(1.2)
    return SAMPLE


if __name__ == "__main__":
    state, port = sys.argv[1], int(sys.argv[2])
    app = build_app(run=slow_fake_run) if state == "live" else build_app(initial_html=STATES[state])
    app.launch(server_port=port, **launch_kwargs())
````

`dev/browser_check.py`:

````python
"""Click through the real page in headless Chrome against the fake engine. Dev tool, not part of the app.

    dev/preview.py live 7895   (in one terminal)      then:   python dev/browser_check.py 7895 dev/shots/browser-check.png
"""
import sys, time
import cdp

port = sys.argv[1]
b = cdp.Browser(port=9500 + int(port) % 100)
b.open(f"http://127.0.0.1:{port}", width=1280, height=1000, wait=6)

def set_value(selector, value):
    return b.js(f"""(() => {{ const el = document.querySelector({selector!r}); if (!el) return 'missing'; 
      const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
      Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, {value!r}); el.dispatchEvent(new Event('input', {{bubbles: true}})); return 'ok'; }})()""")

print("key:", set_value("#api-key input", "sk-test-123"))
print("click Paste tab:", b.js("""(() => { const t = [...document.querySelectorAll('button[role=tab]')].find(x => x.textContent.trim() === 'Paste text'); if (!t) return 'missing'; t.click(); return 'ok'; })()"""))
time.sleep(1)
print("page text:", set_value("#page-text textarea", "Some pasted page text for the check."))
print("role Teacher:", b.js("""(() => { const l = [...document.querySelectorAll('#roles label')].find(x => x.textContent.trim() === 'Teacher'); l.click(); return 'ok'; })()"""))
time.sleep(1)
print("style hidden for non-general role:", b.js("(() => { const s = document.querySelector('#style'); return !s || s.offsetParent === null; })()"))
b.js("document.querySelector('#generate').click()")
seen = []
for _ in range(14):
    time.sleep(0.5)
    text = b.js("document.querySelector('#result').innerText.replace(/\\s+/g,' ').slice(0,90)")
    if not seen or seen[-1] != text:
        seen.append(text)
for t in seen: print("  screen:", t)
time.sleep(2)
print("result shown:", "claims confirmed" in b.js("document.querySelector('#result').innerText"))
print("paste mode skipped the fetching step:", not any("Fetching" in t for t in seen))
print("evidence anchor exists in the live page:", b.js("!!document.querySelector('#ev-1')"))
print("reference 1 links to it:", b.js("document.querySelector('.ptw-main sup a').getAttribute('href')") == "#ev-1")
b.js("document.querySelector('.ptw-main sup a').click()")
time.sleep(1)
print("after clicking reference 1, the result is still shown:", "claims confirmed" in b.js("document.querySelector('#result').innerText"))
print("page hash after the click:", b.js("location.hash"))
print("evidence item 1 is the jump target:", b.js("document.querySelector('#ev-1').matches(':target')"))
print("headings: h1 count =", b.js("document.querySelectorAll('h1').length"))
print("role group has an accessible name:", b.js("document.querySelector('#roles').getAttribute('aria-label')"))
print("placeholder colour:", b.js("getComputedStyle(document.querySelector('#page-text textarea'), '::placeholder').color"))
b.js("document.querySelector('#api-key input').focus()")
print("text box focus ring:", b.js("(() => { const cs = getComputedStyle(document.querySelector('#api-key')); return cs.outlineWidth + ' ' + cs.outlineStyle; })()"))
print("reference link size:", b.js("(() => { const r = document.querySelector('.ptw-main sup a').getBoundingClientRect(); return Math.round(r.width) + 'x' + Math.round(r.height); })()"))
print("tab height:", b.js("Math.round(document.querySelector('button[role=tab]').getBoundingClientRect().height)"))
print("copy toggle height:", b.js("Math.round(document.querySelector('#copy-box button').getBoundingClientRect().height)"))
print("download enabled:", b.js("(() => { const d = document.querySelector('#download'); return !d.disabled && !d.hasAttribute('disabled'); })()"))
b.shot(sys.argv[2] if len(sys.argv) > 2 else "shots/browser-check.png")

# dark system: the page must stay light
b.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark"}])
b.open(f"http://127.0.0.1:{port}", width=1280, height=1000, wait=6)
bg = b.js("getComputedStyle(document.body).backgroundColor")
print("dark system, page background:", bg)
b.shot("dev/shots/dark-system.png")
b.close()
````

`dev/shoot.sh`:

````bash
#!/bin/bash
# usage (from the project folder): ./dev/shoot.sh <state> <port> <width> <outfile> [mobile]
ROOT="$PWD"          # run it from the project folder
cd "$(dirname "$0")"
PY="$ROOT/../../.venv/bin/python"
$PY preview.py "$1" "$2" > /tmp/ptw_preview_$2.log 2>&1 &
PID=$!
for i in $(seq 1 30); do curl -s -o /dev/null http://127.0.0.1:$2 && break; sleep 0.5; done
$PY - "$2" "$3" "$ROOT/$4" "$5" <<'PYEOF'
import sys, cdp
port, width, out, mobile = sys.argv[1], int(sys.argv[2]), sys.argv[3], len(sys.argv) > 4 and sys.argv[4] == "mobile"
b = cdp.Browser(port=9400 + int(port) % 100)
b.open(f"http://127.0.0.1:{port}", width=width, mobile=mobile, wait=6)
b.shot(out)
print("overflow-x:", b.js("document.documentElement.scrollWidth > document.documentElement.clientWidth"), "| viewport", b.js("window.innerWidth"))
b.close()
PYEOF
kill $PID 2>/dev/null; wait $PID 2>/dev/null
echo "saved $4"
````

Make the script executable: `chmod +x dev/shoot.sh`. Run all commands from the project folder.

- [ ] **Step 3: Photograph every screen**

````bash
./dev/shoot.sh result 7871 1280 dev/shots/result-desktop.png
./dev/shoot.sh result 7872 390 dev/shots/result-phone.png mobile
./dev/shoot.sh progress 7873 1280 dev/shots/progress.png
./dev/shoot.sh error 7874 1280 dev/shots/error.png
./dev/shoot.sh empty 7875 1280 dev/shots/empty.png
````

Each command prints `overflow-x: False` (the page does not scroll sideways) and `saved ...`. Open each image and tick every line:

- [ ] Desktop result: two columns, text on the left and the evidence panel on the right, aligned with the form cards above it.
- [ ] Phone result (390px): one column, the evidence panel under the text, no sideways scrolling.
- [ ] Every text box has a clearly visible edge. No grey Gradio panels. No blue anywhere: tabs, pills and links are the terracotta accent.
- [ ] Progress screen: each step has a word (`Done`, `Working`, `Waiting`), so it is readable without colour.
- [ ] Error screen: reads as an alert, says what happened and what to do next.
- [ ] Selecting Teacher hides the Summary style options; selecting General shows them.

- [ ] **Step 4: Click through the real page**

````bash
../../.venv/bin/python dev/preview.py live 7895 &
../../.venv/bin/python dev/browser_check.py 7895 dev/shots/browser-check.png
kill %1
````

Expected, in this order: `key: ok`, `click Paste tab: ok`, `page text: ok`, `style hidden for non-general role: True`, the progress screens (`In progress ... WORKING Reading it with the model`, then `... Checking every quote ...`), `result shown: True`, then the four checks on the numbered references (`evidence anchor exists in the live page: True`, `reference 1 links to it: True`, `after clicking reference 1, the result is still shown: True`, `page hash after the click: #ev-1`, `evidence item 1 is the jump target: True`), then the accessibility measurements (`headings: h1 count = 1`, `role group has an accessible name: Your role`, `placeholder colour: rgb(107, 96, 80)`, `text box focus ring: 3px solid`, `reference link size: 24x29`, `tab height: 44`, `copy toggle height: 44`), then `paste mode skipped the fetching step: True`, `download enabled: True`, and `dark system, page background: rgb(250, 246, 239)` (the page stays cream on a dark-mode system).

- [ ] **Step 5: Ask for an accessibility and design review**

Ask Claude to run its `design:accessibility-review` and `design:design-critique` skills on the screenshots. Fix what they find with a test first when it is testable (a contrast pair, a label), or with a CSS change plus a new screenshot when it is visual.

- [ ] **Step 6: Known limits to put in the README (written down now, so they are not forgotten)**

- Gradio draws its own controls, so the page is polished but not pixel-custom. A fully custom frontend is a later phase.
- The page stays light on a dark-mode system, on purpose. A real dark theme is not built.
- Copy uses the text box's built-in copy icon inside "Copy as markdown", not a custom button.
- OpenAI and Anthropic are not live-tested, and the interface says so.
- Fonts load from Google Fonts. If they cannot load, Georgia is used for headings and the system font for text.
- Keyboard use was checked by the focus rule in the CSS and by Task 11, not by a screen-reader session.
- The progress screen is marked `aria-live`, but Gradio replaces that whole element on each update, and screen readers often do not announce a live region that is inserted fresh. Progress may therefore not be read aloud. The final result and errors use `role="status"` and `role="alert"`, which are more reliable.
- Only Google Chrome was used for the visual and click-through checks.
- The role and style group names come from a small script (`theme.JS`) that sets an `aria-label`, because Gradio renders those groups without a legend. If a future Gradio version adds a real legend, the script can be removed.

- [ ] **Step 7: Commit (optional)**

You decide whether and how to commit. `AI-Infuse` is its own repository, so use whatever checks it uses. If you want a plain command, stage explicit paths and add no `Co-Authored-By` line:

````bash
cd ../.. && git add projects/02-website-summarizer/dev && git commit -m "chore: dev tools for photographing and clicking through the UI" && cd projects/02-website-summarizer
````

### Task 12: Prove the tests can fail

**Files:**
- Create: `dev/mutate.py`

**Interfaces:**
- Consumes: everything above
- Produces: A script that breaks the code on purpose in 19 places and reports whether a test noticed. A test that has never failed has not proved anything.

When this plan was written, a first run of the same idea found one weak spot: nothing would have noticed if the crash handler wrote the API key into the log, because the only test looked at the page and not at the log. `test_an_unexpected_crash_logs_only_the_exception_type` in Task 7 was added because of it. Run this once now, and again after any large change.

- [ ] **Step 1: Create `dev/mutate.py`**

````python
"""Break the code on purpose, one place at a time, and check that a test notices. Dev tool, not part of the app.

Run from the project folder:  ../../.venv/bin/python dev/mutate.py
Every line must start with CAUGHT. A line that starts with SURVIVED means a test is too weak: tighten it before trusting it.
The file is restored after each break, even if the run is interrupted.
"""
import os
import shutil
import subprocess
import sys

MUTATIONS = [
    ("key shown to the user after a crash", "handlers.py", 'outcome["crash"] = True', 'outcome["error"] = str(e)', ["tests/test_handlers.py"]),
    ("key written to the log after a crash", "handlers.py", 'log.error("unexpected %s in generate", type(e).__name__)', 'log.error("unexpected %s in generate with key %s", type(e).__name__, api_key)', ["tests/test_handlers.py"]),
    ("handler passes a keyword the real engine does not have", "handlers.py", "                provider=provider,\n", "                provider_name=provider,\n", ["tests/test_handlers.py"]),
    ("download enabled while working", "handlers.py", 'yield render_progress_html(step, source_kind), _download(None), ""', 'yield render_progress_html(step, source_kind), gr.update(interactive=True), ""', ["tests/test_handlers.py"]),
    ("missing key still calls the engine", "handlers.py", '        yield _error(f"Enter your {label} API key first.", source_kind)\n        return\n', "        pass\n", ["tests/test_handlers.py"]),
    ("theme: no dark overrides", "theme.py", 'settings = {**colours, **{f"{name}_dark": value for name, value in colours.items()}}', "settings = {**colours}", ["tests/test_theme.py"]),
    ("theme: no keyboard focus rule", "theme.py", ":focus-visible, #roles label:focus-within", ".never-matches, #roles label:focus-within", ["tests/test_theme.py"]),
    ("theme: a raw colour outside the tokens", "theme.py", "#generate { min-height: 52px;", "#generate { color: #123456; min-height: 52px;", ["tests/test_theme.py"]),
    ("ui: key box is not a password field", "ui.py", 'type="password",', 'type="text",', ["tests/test_ui.py"]),
    ("theme: placeholder colour removed", "theme.py", "::placeholder { color: var(--ptw-muted); opacity: 1; }", "", ["tests/test_theme.py"]),
    ("ui: the brand is not a heading", "ui.py", '<h1 class="ptw-brand">AI Cited Summarizer</h1>', '<div class="ptw-brand">AI Cited Summarizer</div>', ["tests/test_ui.py"]),
    ("ui: analytics on", "ui.py", "analytics_enabled=False", "analytics_enabled=True", ["tests/test_ui.py"]),
    ("view: result text not escaped", "view.py", "<li>{escape(item.text)} <sup>", "<li>{item.text} <sup>", ["tests/test_view.py"]),
    ("view: evidence quote not escaped", "view.py", "<q>{escape(quote)}</q>", "<q>{quote}</q>", ["tests/test_view.py"]),
    ("view: error message not escaped", "view.py", "<p>{escape(_sentence(message))}</p>", "<p>{_sentence(message)}</p>", ["tests/test_view.py"]),
    ("tokens: muted text too pale", "tokens.py", '"muted": "#6b6050"', '"muted": "#a09585"', ["tests/test_tokens.py"]),
    ("tokens: control border too faint", "tokens.py", '"border_control": "#8a7e6c"', '"border_control": "#e0d4bf"', ["tests/test_tokens.py"]),
    ("engine: checking step never reported", "engine.py", '    notify("checking")\n', "", ["tests/test_engine.py"]),
    ("engine: style ignored", "presets.py", 'instruction = STYLES[style] if preset.id == "general" and style else spec.instruction', "instruction = spec.instruction", ["tests/test_presets.py", "tests/test_engine.py"]),
]


def try_mutation(label, path, old, new, tests):
    text = open(path).read()
    if old not in text:
        return f"SKIPPED  {label}: the text to break was not found, update dev/mutate.py"
    shutil.copy2(path, path + ".bak")  # copy2 keeps the modified time, so Python sees the restored file as the original
    try:
        open(path, "w").write(text.replace(old, new, 1))
        # Do not write bytecode: a broken value of the same length as the original, edited within one second, would otherwise
        # leave a stale compiled copy behind that Python trusts (it checks only the size and the modified time).
        result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-W", "ignore", "-p", "no:cacheprovider", *tests], capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    finally:
        shutil.move(path + ".bak", path)
    summary = result.stdout.strip().splitlines()[-1] if result.stdout.strip() else "no output"
    return f"{'CAUGHT  ' if result.returncode != 0 else 'SURVIVED'} {label}: {summary}"


if __name__ == "__main__":
    lines = [try_mutation(*m) for m in MUTATIONS]
    print("\n".join(lines))
    sys.exit(1 if any(not line.startswith("CAUGHT") for line in lines) else 0)
````

- [ ] **Step 2: Run it**

````bash
../../.venv/bin/python dev/mutate.py
````

Expected: 19 lines, each starting with `CAUGHT`, and the script exits with 0. If a line says `SURVIVED`, that test is too weak: tighten it, then run again. If a line says `SKIPPED`, the code it breaks was changed and `dev/mutate.py` needs the new text.

- [ ] **Step 3: Run the whole suite once more**

Run: `../../.venv/bin/python -m pytest -q`

Expected: PASS (136 passed, 2 skipped, 8 warnings in 3.47s)

- [ ] **Step 4: Commit (optional)**

You decide whether and how to commit. `AI-Infuse` is its own repository, so use whatever checks it uses. If you want a plain command, stage explicit paths and add no `Co-Authored-By` line:

````bash
cd ../.. && git add projects/02-website-summarizer/dev/mutate.py && git commit -m "chore: mutation check for the UI tests" && cd projects/02-website-summarizer
````

---

## After this plan

1. Run the app once with your own Groq key and a real page: `../../.venv/bin/python app.py`. Compare what you see with the screenshots, and compare the claims in a result with the quotes in its evidence panel.
2. Then Plan 3, shipping.

## Self-review against the spec

- Studio style, two-column result, evidence panel with words not only colour: Tasks 1, 4, 8, 11.
- Role tiles, summary style for General, link and paste tabs, provider and key box, not-live-tested labels: Tasks 2, 3, 5, 9.
- Real progress steps, specific errors with a next action ("use the Paste text tab"): Tasks 3, 5, 7.
- Key handling (password field, never stored, never logged, never shown): Tasks 7, 10.
- Download as `.md` and copy as markdown: Tasks 6, 9.
- Accessibility: contrast tests (Task 1), visible focus on every control including text boxes, readable placeholders, 44px targets, a named role group, one `h1`, reduced motion, phone layout (Task 8), and the audit of the running page (Task 11, with its measurements).
- Not covered on purpose: a custom dark theme, a screen-reader session, accounts and history, deployment.
- Differences from the mockup you chose, and why: the evidence panel shows only confirmed quotes plus a count of removed claims (the engine does not keep removed claims, and showing invented text would be worse); Copy is the text box's built-in icon instead of a custom button, because custom JavaScript for the clipboard was not needed.
