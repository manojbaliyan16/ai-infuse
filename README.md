# AI Infuse

Small, working AI apps built in public, on the way from first LLM call to agentic AI.

Each project is a small app you can run in a few minutes, with a short write-up of what I built and what I learned. New projects land here first, then get shared on LinkedIn.

## Projects

| # | Project | What it does | Stack | Status |
|---|---------|--------------|-------|--------|
| 01 | [First LLM call](projects/01-first-llm-call) | Chat with a model through the OpenAI-compatible API (Groq) | openai, python-dotenv | Done |
| 02 | [AI Cited Summarizer](projects/02-website-summarizer) | Summaries and role-based work output where every claim is checked against a quote on the page | requests, BeautifulSoup, Gradio, Groq / OpenAI / Anthropic | Built, not deployed yet |
| 03 | [AI Arena Clone](projects/03-arena-clone) | Two real models answer one prompt, you vote without knowing who wrote what, then see the score | Gradio, Groq (gpt-oss-120b and Qwen 3.8 27B), SQLite | Built, not deployed yet |
| 04 | [Smart Shop Assistant](projects/04-smart-shop-assistant) | A tool-using agent that answers price, stock and budget questions, built with its own loop and again with `create_agent` | LangChain, Groq (gpt-oss-120b), Gradio | Built, not deployed yet |

### View in your browser

Clicking an HTML file in this repository shows only its source. Use these links to see the pages:

- [Smart Shop Assistant: how the agent works](https://manojbaliyan16.github.io/ai-infuse/projects/04-smart-shop-assistant/docs/how_the_agent_works.html), with small clickable demos
- [Smart Shop Assistant: the whole flow](https://manojbaliyan16.github.io/ai-infuse/projects/04-smart-shop-assistant/docs/flow.html), an animated sequence diagram

## Roadmap

LLM API calls -> small apps with a UI -> local models (Ollama) -> RAG -> tool use -> agents -> multi-agent workflows.

## Quickstart

```bash
git clone https://github.com/manojbaliyan16/ai-infuse.git
cd ai-infuse
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your key
python projects/01-first-llm-call/main.py
```

A free Groq key (console.groq.com) is enough for every project. OpenAI keys work too: change `base_url` and `model`.

## Repo layout

```
projects/   one folder per app, each with its own README
docs/       post templates and notes
```

## About

Built by Manoj Kumar while learning AI engineering. Feedback and ideas are welcome: open an issue.

Licensed under MIT.
