"""Record docs/demo.gif by driving the REAL app in headless Chrome. Dev tool, not part of the app.

    ../../.venv/bin/python dev/make_demo_gif.py

It uses the no-key sample flow, so it needs no API key and makes no model call. The result screen says
"Example result ... no model was used", and that label stays visible in the frames.
"""
import base64
import io
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import cdp  # noqa: E402
from app import launch_kwargs  # noqa: E402
from summarizer.screen.ui import build_app  # noqa: E402

WIDTH, HEIGHT, OUT_WIDTH = 1280, 1190, 960
OUT = os.path.join(ROOT, "docs", "demo.gif")
FONT = next((p for p in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf") if os.path.exists(p)), None)

demo = build_app()
_, url, _ = demo.launch(prevent_thread_lock=True, quiet=True, **launch_kwargs())
b = cdp.Browser(port=9611)
b.open(url, width=WIDTH, height=HEIGHT, wait=6)
frames: list[tuple[Image.Image, int]] = []


def caption(image: Image.Image, text: str) -> Image.Image:
    bar = 64
    canvas = Image.new("RGB", (image.width, image.height + bar), "#2a2520")
    canvas.paste(image, (0, 0))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(FONT, 28) if FONT else ImageFont.load_default()
    box = draw.textbbox((0, 0), text, font=font)
    draw.text(((canvas.width - (box[2] - box[0])) / 2, image.height + (bar - (box[3] - box[1])) / 2 - 4), text, fill="#fffdf9", font=font)
    return canvas


def snap(text: str, seconds: float):
    data = b.call("Page.captureScreenshot", format="png", clip={"x": 0, "y": 0, "width": WIDTH, "height": HEIGHT, "scale": 1})["data"]
    image = Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")
    image = image.resize((OUT_WIDTH, round(HEIGHT * OUT_WIDTH / WIDTH)), Image.LANCZOS)
    frames.append((caption(image, text), int(seconds * 1000)))


def find(selector: str, text: str | None = None) -> str:
    """JS that returns the element: the first match, or the first whose text equals `text`."""
    if text is None:
        return f"document.querySelector({selector!r})"
    return f"[...document.querySelectorAll({selector!r})].find(x => x.textContent.trim() === {text!r})"


def ring(selector: str, text: str | None = None):
    b.js(f"(() => {{ const e = {find(selector, text)}; e.style.outline = '4px solid #2a2520'; e.style.outlineOffset = '3px'; }})()")


def click(selector: str, text: str | None = None, wait: float = 1.0):
    assert b.js(f"(() => {{ const e = {find(selector, text)}; if (!e) return false; e.style.outline = ''; e.click(); return true; }})()"), (selector, text)
    time.sleep(wait)


try:
    snap("AI Cited Summarizer: every claim checked against the page", 2.2)

    ring("#ptw-left button", "News article")
    snap("1. Pick a sample page (no API key needed)", 1.2)
    click("#ptw-left button", "News article")
    snap("The article text fills the box", 1.4)

    ring("#tone label", "Snarky")
    snap("2. Choose a personality", 1.0)
    click("#tone label", "Snarky")

    ring("#generate")
    snap("3. Press Generate", 0.9)
    click("#generate", wait=2.5)
    snap("Every claim comes with a quote from the page", 3.0)

    ring(".ptw-main sup a")
    snap("4. Click a number to see its evidence", 1.2)
    click(".ptw-main sup a", wait=1.0)
    snap("The quote is found on the page, and the app checked it", 3.0)

    b.js("history.replaceState(null, '', location.pathname)")
    ring("#tone label", "Friendly")
    snap("5. Change the personality", 1.0)
    click("#tone label", "Friendly")
    click("#generate", wait=2.5)
    snap("Same quotes, different voice", 3.0)
finally:
    b.close()
    demo.close()

images = [f.convert("P", palette=Image.ADAPTIVE, colors=96) for f, _ in frames]
images[0].save(OUT, save_all=True, append_images=images[1:], duration=[d for _, d in frames], loop=0, optimize=True, disposal=2)
size = os.path.getsize(OUT) / 1024 / 1024
print(f"saved {OUT}: {len(frames)} frames, {size:.2f} MB, {images[0].width}x{images[0].height}")
for i, (f, d) in enumerate(frames):
    f.save(f"/private/tmp/claude-501/-Users-manojkumar-Academy-AI-ML/6714d753-8d35-4c8c-8262-4f3844a78612/scratchpad/frame{i}.png")
