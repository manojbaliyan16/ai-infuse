"""Record docs/demo.gif by driving the REAL app in headless Chrome, with a REAL battle. Dev tool, not part of the app.

    ../../.venv/bin/python dev/make_demo_gif.py            real models: uses about 2 Groq requests, needs GROQ_API_KEY in .env
    ../../.venv/bin/python dev/make_demo_gif.py --fake X   fake models, writes to X: only for testing this script

The battle goes into a temporary database. The key is in .env, never typed on screen, and the key box stays closed.
"""
import base64
import io
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import cdp  # noqa: E402
from app import launch_kwargs  # noqa: E402
from arena_clone.screen.ui import build_app  # noqa: E402

FAKE = "--fake" in sys.argv
OUT = sys.argv[sys.argv.index("--fake") + 1] if FAKE else os.path.join(ROOT, "docs", "demo.gif")
WIDTH, HEIGHT, OUT_WIDTH = 1100, 1000, 960
PROMPT = "Explain what a hash map is, in three sentences."
FONT = next((p for p in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf") if os.path.exists(p)), None)

os.environ["ARENA_DB"] = str(Path(tempfile.mkdtemp()) / "demo.db")
if FAKE:
    from dev_fake import fake_ask  # noqa: E402
    from arena_clone.config import PAIR  # noqa: E402

    demo = build_app(ask=fake_ask, list_models=lambda key: list(PAIR), env={"GROQ_API_KEY": "not-a-key"})
else:
    from dotenv import load_dotenv  # noqa: E402

    load_dotenv()
    demo = build_app()
_, url, _ = demo.launch(prevent_thread_lock=True, quiet=True, **launch_kwargs())
b = cdp.Browser(port=9811)
b.open(url, width=WIDTH, height=HEIGHT, wait=6)
frames: list[tuple[Image.Image, int]] = []


def caption(image, text):
    bar = 64
    canvas = Image.new("RGB", (image.width, image.height + bar), "#2a2520")
    canvas.paste(image, (0, 0))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(FONT, 28) if FONT else ImageFont.load_default()
    box = draw.textbbox((0, 0), text, font=font)
    draw.text(((canvas.width - (box[2] - box[0])) / 2, image.height + (bar - (box[3] - box[1])) / 2 - 4), text, fill="#fffdf9", font=font)
    return canvas


def snap(text, seconds):
    data = b.call("Page.captureScreenshot", format="png")["data"]  # the window as it is now, including its scroll position
    image = Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")
    frames.append((caption(image.resize((OUT_WIDTH, round(HEIGHT * OUT_WIDTH / WIDTH)), Image.LANCZOS), text), int(seconds * 1000)))


def ring(selector):
    b.js(f"(() => {{ const e = document.querySelector({selector!r}); e.style.outline = '4px solid #2a2520'; e.style.outlineOffset = '3px'; }})()")


def click(selector):
    b.js(f"(() => {{ const e = document.querySelector({selector!r}); e.style.outline = ''; e.click(); }})()")


def wait_for(expression, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if b.js(expression):
            return
        time.sleep(0.5)
    raise SystemExit(f"timed out waiting for: {expression}")


try:
    snap("AI Arena Clone: two real models, one blind vote", 2.2)
    b.js(f"""(() => {{ const el = document.querySelector('#prompt textarea');
      Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(el, {PROMPT!r}); el.dispatchEvent(new Event('input', {{bubbles: true}})); }})()""")
    time.sleep(0.5)
    snap("1. Type a prompt", 1.6)
    ring("#battle")
    snap("2. Start the battle", 1.0)
    click("#battle")
    time.sleep(0.8)
    snap("Both models answer the same question", 1.4)
    wait_for("document.querySelectorAll('.arena-answer').length === 2", 90)
    time.sleep(0.5)
    snap("3. Two answers, and you do not know who wrote which", 4.0)
    ring("#vote-a")
    snap("4. Vote for the better answer (a demo vote)", 1.4)
    click("#vote-a")
    wait_for("document.querySelectorAll('.arena-table tbody tr').length === 2", 20)
    time.sleep(0.5)
    b.js("window.scrollTo(0, document.documentElement.scrollHeight)")  # the result is taller than the window: show its bottom
    time.sleep(0.4)
    snap("5. Now you see who wrote what, and the score so far", 4.5)
finally:
    b.close()
    demo.close()

images = [f.convert("P", palette=Image.ADAPTIVE, colors=96) for f, _ in frames]
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
images[0].save(OUT, save_all=True, append_images=images[1:], duration=[d for _, d in frames], loop=0, optimize=True, disposal=2)
print(f"saved {OUT}: {len(frames)} frames, {os.path.getsize(OUT) / 1024 / 1024:.2f} MB, {images[0].width}x{images[0].height}")
