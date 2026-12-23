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

def click_text(selector, text):
    return b.js(f"""(() => {{ const l = [...document.querySelectorAll({selector!r})].find(x => x.textContent.trim() === {text!r}); if (!l) return 'missing'; l.click(); return 'ok'; }})()""")

def result_text():
    return b.js("document.querySelector('#result').innerText.replace(/\\s+/g,' ')")

# 1. no key: a sample and a personality give a saved example
print("click sample News article:", click_text("#ptw-left button", "News article"))
time.sleep(1)
print("sample text filled the box:", "Harbor City" in b.js("document.querySelector('#source textarea').value"))
print("personality Friendly:", click_text("#tone label", "Friendly"))
b.js("document.querySelector('#generate').click()")
time.sleep(2)
friendly = result_text()
print("no-key example shown:", "no model was used" in friendly and "4 of 4 claims confirmed" in friendly)
print("personality Snarky:", click_text("#tone label", "Snarky"))
b.js("document.querySelector('#generate').click()")
time.sleep(2)
print("example changes with the personality:", result_text() != friendly)

# 2. own text with no key asks for the key
print("own text:", set_value("#source textarea", "Some pasted page text for the check."))
b.js("document.querySelector('#generate').click()")
time.sleep(2)
print("no key and own text asks for the key:", "Enter your Groq API key" in result_text())

# 3. with a key: pasted text skips fetching, a link without https shows fetching
print("key:", set_value("#api-key input", "sk-test-123"))
print("role Teacher:", click_text("#roles label", "Teacher"))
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
print("pasted text skipped the fetching step:", not any("Fetching" in t for t in seen))
print("link without https:", set_value("#source textarea", "example.com/article"))
b.js("document.querySelector('#generate').click()")
seen = []
for _ in range(14):
    time.sleep(0.5)
    text = b.js("document.querySelector('#result').innerText.replace(/\\s+/g,' ').slice(0,90)")
    if not seen or seen[-1] != text:
        seen.append(text)
print("a link shows the fetching step:", any("Fetching" in t for t in seen))
time.sleep(2)
print("evidence anchor exists in the live page:", b.js("!!document.querySelector('#ev-1')"))
print("reference 1 links to it:", b.js("document.querySelector('.ptw-main sup a').getAttribute('href')") == "#ev-1")
b.js("document.querySelector('.ptw-main sup a').click()")
time.sleep(1)
print("after clicking reference 1, the result is still shown:", "claims confirmed" in b.js("document.querySelector('#result').innerText"))
print("page hash after the click:", b.js("location.hash"))
print("evidence item 1 is the jump target:", b.js("document.querySelector('#ev-1').matches(':target')"))
print("headings: h1 count =", b.js("document.querySelectorAll('h1').length"))
print("role group has an accessible name:", b.js("document.querySelector('#roles').getAttribute('aria-label')"))
print("placeholder colour:", b.js("getComputedStyle(document.querySelector('#source textarea'), '::placeholder').color"))
b.js("document.querySelector('#api-key input').focus()")
print("text box focus ring:", b.js("(() => { const cs = getComputedStyle(document.querySelector('#api-key')); return cs.outlineWidth + ' ' + cs.outlineStyle; })()"))
print("reference link size:", b.js("(() => { const r = document.querySelector('.ptw-main sup a').getBoundingClientRect(); return Math.round(r.width) + 'x' + Math.round(r.height); })()"))
print("sample button height:", b.js("Math.round(document.querySelector('#sample-news').getBoundingClientRect().height)"))
print("personality group has an accessible name:", b.js("document.querySelector('#tone').getAttribute('aria-label')"))
print("download button height:", b.js("Math.round(document.querySelector('#download').getBoundingClientRect().height)"))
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
