# Website Summarizer: build plan

Goal: paste a URL, get a short summary, in a Gradio page you can share on GitHub and LinkedIn.

NOTE: the product direction has grown into AI Cited Summarizer (role-based, verified outputs). Design: `docs/superpowers/specs/2026-12-23-ai-cited-summarizer-design.md`. Test-first engine plan (12 tasks): `docs/superpowers/plans/2026-12-23-ai-cited-summarizer-engine.md`. This file tracks the original summarizer, Parts A to F, until the new plan replaces Part D onward.

How we work: you write each step, Claude gives one step at a time and reviews it. Tick a box only when its "Done when" is true.

Run everything from the `AI-Infuse` folder with `.venv/bin/python <file>`.

## Part A: Scraper (`scraper.py`) - DONE

- [x] Steps 1-12: imports, headers, fetch, parse, title, remove noise, extract text, trim, return one string, error handling, self-test
- [x] Extras: `https://` added when missing, short `Error: ...` messages, `MAX_CHARS` and `NOISE_TAGS` constants

Contract: `fetch_website_contents(url)` returns `"Title: ...\n\n<text>"` or a string starting with `Error:`.

## Part B: Model call (`summarize.py`)

- [x] B1. Imports: `os`, `OpenAI`, `load_dotenv`, `fetch_website_contents` from `scraper`
- [x] B2. Setup: `load_dotenv()`, constant `MODEL = "openai/gpt-oss-120b"`, client with `GROQ_API_KEY` and the Groq `base_url` (copy from project 01). No OpenAI key is needed.
- [x] B3. Shell: `summarize(url)` returns `""`
- [x] B4. Fetch first: call the scraper; if the result starts with `Error:`, return it and make no model call
- [x] B5. Model call: `client.chat.completions.create(...)` with a `system` message and a `user` message holding the page text
- [x] B6. Return `response.choices[0].message.content`
- [x] B7. Self-test block: `example.com` and a made-up URL

Done when: `example.com` prints a short summary, and the made-up URL prints your `Error:` message instantly with no model call.

## Part C: Better prompt

- [x] C1. Rewrite the system prompt: markdown output, what the page is, 3 to 5 key points, "not enough content" if the page is thin
- [ ] C2. Try it on 4 pages (news, Wikipedia, blog, a thin page) and tweak the prompt after each

Done when: the 4 summaries are accurate and nothing is invented.

## Part D: Gradio UI (`app.py`)

- [x] D1. Textbox for the URL, a button, a markdown output; the button calls `summarize`
- [x] D2. Show `Error:` messages as pop-ups (no model call happens), Flag button removed
- [x] D3. Summary style (short, detailed, bullets). Done in the new UI for the General role (UI plan, Tasks 2, 3 and 9).
- [x] D4. Output appears as it is produced. Done in the new UI as real progress steps (UI plan, Tasks 3 and 7). The model's own text is not streamed, because the result is only shown after every quote is checked.

Done when: `.venv/bin/python projects/02-website-summarizer/app.py` opens a page that works for good and bad URLs.

## Part E: Test and note limits

- [ ] E1. Run 5 URLs: news, Wikipedia, blog, bad URL, JavaScript-heavy page
- [ ] E2. Write down what failed and why (these go in the README "Limitations")

Known limits to mention: JavaScript-rendered pages return little text, text is cut at 5,000 characters, page text goes into the prompt so a hostile page could try to steer the model (prompt injection).

## Part F: Ship it

- [ ] F1. Project README: one-line description, screenshot or GIF, 3-command quickstart, "How it works", "Limitations"
- [ ] F2. Check the key is only in `.env` (git-ignored) and `.env.example` is in the repo
- [ ] F3. Set project 02 to "Done" in the main README table
- [ ] F4. LinkedIn post from `docs/post-template.md`: what you learned (User-Agent header, checking errors before a paid call, the one page that failed), the GIF, the repo link, one thing to improve next
- [ ] F5. Optional: deploy free on Hugging Face Spaces so people can try it from a link

## Resume point

Engine plan: Tasks 1 to 10 built and passing. Still open: Task 11 (you copy exact quotes from the saved pages, then the 90 percent check) and Task 12 (one live Groq check).
UI plan (`docs/superpowers/plans/2026-12-23-ai-cited-summarizer-ui.md`): all 12 tasks built, 135 tests pass, 18 deliberate breaks all caught, five screens photographed, click-through and accessibility measurements pass. Not yet done: a real model through the UI (run `../../.venv/bin/python app.py` once with your Groq key), then Plan 3 (README with limits, GIF from a real run, deploy, post).
The earlier simple app is kept as `app_simple.py`.
