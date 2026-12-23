"""Click through the real page in headless Chrome against the preview app (fake models). Dev tool, not part of the app.

    ../../.venv/bin/python dev/preview.py 7871 &        then:    ../../.venv/bin/python dev/browser_check.py 7871 [mobile]
Screenshots go to dev/shots/ (git-ignored). Run it from the project folder.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp  # noqa: E402

port = sys.argv[1]
mobile = len(sys.argv) > 2 and sys.argv[2] == "mobile"
width = 390 if mobile else 1280
tag = "phone" if mobile else "desktop"
os.makedirs("dev/shots", exist_ok=True)
b = cdp.Browser(port=9700 + int(port) % 100)
b.open(f"http://127.0.0.1:{port}", width=width, height=1000, mobile=mobile, wait=6)
NAMES = ["gpt-oss", "qwen", "alibaba", "openai"]


def set_value(selector, value):
    return b.js(f"""(() => {{ const el = document.querySelector({selector!r}); if (!el) return 'missing';
      const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
      Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, {value!r}); el.dispatchEvent(new Event('input', {{bubbles: true}})); return 'ok'; }})()""")


def visible(selector):
    return b.js(f"(() => {{ const e = document.querySelector({selector!r}); return !!e && e.offsetParent !== null; }})()")


def page_text():
    return b.js("document.body.innerText.toLowerCase()")


print("viewport:", b.js("window.innerWidth"), "| mobile:", mobile)
print("h1 count:", b.js("document.querySelectorAll('h1').length"))
print("vote buttons hidden at the start:", not visible("#vote-a"))
print("no model name on the page at the start:", not any(n in page_text() for n in NAMES))
print("prompt:", set_value("#prompt textarea", "Explain what a hash map is."))
b.js("document.querySelector('#battle').click()")
seen = []
for _ in range(20):
    time.sleep(0.4)
    text = b.js("document.querySelector('#status').innerText.replace(/\\s+/g,' ').slice(0,40)")
    if not seen or seen[-1] != text:
        seen.append(text)
print("status while waiting:", seen)
time.sleep(1.5)
print("two answers shown:", b.js("document.querySelectorAll('.arena-answer').length") == 2)
print("four vote buttons shown:", all(visible(f"#vote-{c}") for c in ("a", "b", "tie", "both_bad")))
print("vote button height:", b.js("Math.round(document.querySelector('#vote-a').getBoundingClientRect().height)"))
print("battles left shown:", "battles left today at your groq limit: 64" in page_text())
print("no model name before the vote:", not any(n in page_text() for n in NAMES))
print("no sideways scroll:", not b.js("document.documentElement.scrollWidth > document.documentElement.clientWidth"))
b.shot(f"dev/shots/arena-answers-{tag}.png")
b.js("document.querySelector('#vote-b').click()")
time.sleep(2)
print("vote buttons hidden after the vote:", not visible("#vote-a"))
text = page_text()
print("reveal names both models:", "gpt-oss-120b (openai)" in text and "qwen 3.8 27b (alibaba cloud)" in text)
print("score table shown:", b.js("document.querySelectorAll('.arena-table tbody tr').length") == 2)
print("verdict asks for more votes:", "too few votes to call a winner" in text)
print("no sideways scroll after the vote:", not b.js("document.documentElement.scrollWidth > document.documentElement.clientWidth"))
def press_tab():
    for kind in ("keyDown", "keyUp"):
        b.call("Input.dispatchKeyEvent", type=kind, key="Tab", code="Tab", windowsVirtualKeyCode=9)
    time.sleep(0.2)


b.js("document.querySelector('#prompt textarea').focus()")
reached = []
for _ in range(8):
    press_tab()
    reached.append(b.js("document.activeElement.id || document.activeElement.tagName"))
    if reached[-1] == "battle":
        break
print("Tab from the prompt reaches Start battle:", reached)
print("keyboard focus ring on Start battle:", b.js("getComputedStyle(document.activeElement).outlineWidth + ' ' + getComputedStyle(document.activeElement).outlineStyle"))
print("page background:", b.js("getComputedStyle(document.body).backgroundColor"))
b.shot(f"dev/shots/arena-reveal-{tag}.png")
b.close()
