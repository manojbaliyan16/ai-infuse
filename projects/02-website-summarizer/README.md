# AI Cited Summarizer

Turn a web page or an article into a summary or a piece of work output, where every claim comes with a quote from the page and the app checks that the quote is really there.

![AI Cited Summarizer demo](docs/demo.gif)

The demo uses the built-in sample pages, which need no API key. Their results are written in advance and labelled "Example result, no model was used". Every quote in them goes through the same check as a real model answer.

## Why it exists

A model that summarizes a page can quietly invent a fact. Here the model must return, for each claim, an exact quote from the page. The app then looks for that quote in the page text and for every number in the claim. A claim that fails is removed, and the screen says how many were removed. It does not prove a claim is true, only that its quote and numbers are on the page, so read the evidence before you rely on a result.

## What you can do

- Paste a link (it does not need `https://`) or paste the article text into one box.
- Pick a role: Teacher, Marketer, Analyst, Recruiter, Sales or General. Each role gives different sections, for example a Teacher gets key points, vocabulary, quiz questions and discussion questions.
- Pick a personality: Friendly, Snarky, Explain like I'm 5 or Professional. It changes the wording of the statements, not the quotes.
- See each claim with a numbered link to its quote under "Evidence from the page".
- Download the result as markdown, or copy it.

Sections that the model drafts from the page (such as discussion questions or an outreach message) are labelled "Draft". A draft that uses a fact whose quote was not found is flagged.

## Run it

```bash
cd projects/02-website-summarizer
python app.py
```

Install the packages first with `pip install -r ../../requirements.txt` from this folder.

Click a sample page and press Generate to try it without a key. To use a real model, choose a provider, paste your own API key into the key box and press Generate. The key is used for one request, is never saved or logged, and is not read from `.env` by this app. Groq has a free key at console.groq.com.

## How it works

```text
link or text -> fetch and clean (first 5000 characters) -> model returns JSON with a quote per claim
             -> check every quote and number against the page -> show confirmed claims with evidence
```

| File | Job |
|------|-----|
| `scraper.py` | fetch a page, strip menus and scripts, specific error messages |
| `presets.py` | the six roles, the personalities and the prompt |
| `providers.py` | one call for Groq, OpenAI or Anthropic, with fixed error messages |
| `verify.py` | normalise text, find a quote on the page, check numbers |
| `engine.py` | the whole run: fetch, ask, verify, retry once on an unreadable answer |
| `samples.py` | three made-up sample pages with pre-written, checked examples |
| `handlers.py`, `ui.py`, `view.py`, `theme.py` | the Gradio page, all HTML escaped |

Page text goes to the model only inside `<page>` tags and is treated as data, not instructions.

## Tests

```bash
python -m pytest
```

160 tests pass and 2 are skipped. The 2 skipped tests check the quote matcher against saved real pages and wait for quote files that I still have to write by hand, so the accuracy of the matcher on real pages is not measured yet. `dev/mutate.py` breaks the code in 19 deliberate ways, for example leaking the key or dropping HTML escaping, and every break is caught by a test. `dev/make_demo_gif.py` records the GIF above from the running app.

The design, the build plans and the order the tests were written are in `../../docs/superpowers/`.

## What I have not verified

- Groq is the only provider tried with a real key, in a handful of manual runs. OpenAI and Anthropic are tested with fake clients only, and the page says so.
- The checker's accuracy on real pages across many sites has not been measured.
- Visual and click-through checks used Google Chrome only. No screen-reader session was done.

## Known limits

- Only the first 5000 characters of a page are used, and the screen says when a page was cut.
- Pages that need a login, block automated access or build their text with JavaScript cannot be fetched. Paste the article text instead.
- The built-in samples are the only way to try the app without a key.
- Gradio draws its own controls, so the page is polished but not pixel-custom. A custom frontend is a possible later step.
- The page stays light on a dark-mode system, on purpose. A dark theme is not built.
- Fonts load from Google Fonts. If they cannot load, Georgia and the system font are used.
- The progress screen may not be read aloud by a screen reader, because Gradio replaces that element on each update. The result and errors use `role="status"` and `role="alert"`.

## Ideas to extend

- A live-key demo GIF and a hosted demo
- More roles (for example Lawyer or Journalist)
- A compare-two-pages mode
