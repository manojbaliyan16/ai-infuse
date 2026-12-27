"""The function the Generate button calls. It checks the input, runs the engine in a thread so progress can stream,
and turns every outcome into HTML. It never stores the API key and never shows raw exception text."""
import logging
import queue
import re
import tempfile
import threading
from pathlib import Path

import gradio as gr

from summarizer.answering.engine import run as engine_run
from summarizer.models import AppError, Result
from summarizer.answering.providers import PROVIDERS
from summarizer.screen.render import result_to_markdown
from summarizer.answering.samples import demo_result, find_sample
from summarizer.screen.view import error_hint, render_error_html, render_progress_html, render_result_html

log = logging.getLogger("ai_cited_summarizer")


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


def split_source(source: str) -> tuple[str, str, str]:
    """One box takes a link or article text. Returns (kind, url, text). No spaces and a dot means a link."""
    cleaned = (source or "").strip()
    if cleaned and not re.search(r"\s", cleaned) and ("." in cleaned or cleaned.lower().startswith(("http://", "https://"))):
        return "link", cleaned, ""
    return "paste", "", cleaned


def generate(role, style, tone, provider, api_key, model, source, *, run=engine_run):
    """Generator for Gradio: yields (result_html, download_button_update, markdown_text)."""
    label = PROVIDERS.get(provider, {}).get("label", "provider")
    source_kind, url, text = split_source(source)
    if not text and not url:
        yield _error("Enter a page link or paste the article text first.", source_kind)
        return
    if not api_key or not api_key.strip():
        sample_id = find_sample(text)
        if sample_id and tone:
            try:
                result = demo_result(sample_id, tone)
            except AppError as e:
                yield _error(str(e), source_kind)
                return
            yield render_result_html(result), _download(write_markdown(result)), result_to_markdown(result)
            return
        yield _error(f"Enter your {label} API key first.", source_kind)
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
                tone=tone or None,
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
