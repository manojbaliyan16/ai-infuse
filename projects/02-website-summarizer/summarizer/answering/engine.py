import json

from summarizer.models import AppError, EmptyAnswerError, Item, Page, Result, Section, UnreadableAnswerError
from summarizer.answering.presets import PRESETS, STYLES, TONES, Preset, build_system_prompt
from summarizer.answering.providers import generate
from summarizer.reading.scraper import MAX_CHARS, fetch_page
from summarizer.reading.verify import numbers_supported, quote_in_page


def _strip_fence(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else ""
        raw = raw.rsplit("```", 1)[0]
    return raw.strip()


def parse_model_output(raw: str, preset: Preset) -> list[Section]:
    try:
        data = json.loads(_strip_fence(raw))
    except ValueError:
        raise UnreadableAnswerError("the model's answer could not be read") from None
    if not isinstance(data, dict) or not isinstance(data.get("sections"), list):
        raise UnreadableAnswerError("the model's answer had the wrong shape")

    specs = {spec.heading.lower(): spec for spec in preset.sections}
    sections = []
    for raw_section in data["sections"]:
        if not isinstance(raw_section, dict):
            continue
        spec = specs.get(str(raw_section.get("heading", "")).lower())
        if spec is None:
            continue
        items = []
        for raw_item in raw_section.get("items") or []:
            if not isinstance(raw_item, dict) or not str(raw_item.get("text", "")).strip():
                continue
            facts = raw_item.get("facts")
            items.append(
                Item(
                    text=str(raw_item["text"]).strip(),
                    quote=str(raw_item.get("quote") or ""),
                    facts=[str(f) for f in facts] if isinstance(facts, list) else [],
                )
            )
        sections.append(Section(heading=spec.heading, kind=spec.kind, items=items))
    return sections


def verify_sections(sections: list[Section], page_text: str) -> tuple[list[Section], int, int]:
    """Drop grounded items that fail the checks, flag drafted items that cite unconfirmed facts."""
    confirmed = total = 0
    checked = []
    for section in sections:
        if section.kind == "grounded":
            kept = []
            for item in section.items:
                total += 1
                if quote_in_page(item.quote, page_text) and numbers_supported(item.text, page_text):
                    kept.append(item)
                    confirmed += 1
            if kept:
                checked.append(Section(section.heading, section.kind, kept))
        else:
            for item in section.items:
                item.flagged = any(not quote_in_page(fact, page_text) for fact in item.facts)
            if section.items:
                checked.append(section)
    return checked, confirmed, total


def _ask_model(generator, provider, api_key, system, user, model, preset) -> list[Section]:
    last_error = None
    for _ in range(2):
        try:
            raw = generator(provider, api_key, system, user, model=model)
            return parse_model_output(raw, preset)
        except (EmptyAnswerError, UnreadableAnswerError) as e:
            last_error = e
    raise AppError(f"{last_error}, try again") from None


def run(
    *,
    role: str,
    provider: str,
    api_key: str,
    url: str | None = None,
    text: str | None = None,
    model: str | None = None,
    style: str | None = None,
    tone: str | None = None,
    on_step=None,
    fetch=fetch_page,
    generator=generate,
) -> Result:
    preset = PRESETS.get(role)
    if preset is None:
        raise AppError("choose a role from the list")

    if style is not None and style not in STYLES:
        raise AppError("choose a summary style from the list")
    if tone is not None and tone not in TONES:
        raise AppError("choose a personality from the list")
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

    system = build_system_prompt(preset, style, tone)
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
