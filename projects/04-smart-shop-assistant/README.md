# Smart Shop Assistant

A chat assistant for a small shop, built as an **AI agent** with LangChain and Groq. Ask about a price, the stock or what fits your budget. Every number comes from the shop's own data through tools, not from the model's memory.

![Demo of the Smart Shop Assistant answering three questions](docs/demo.gif)

The demo was recorded from the real app with real model replies.

## What it can do

| You ask | Tool the model picks | Where the answer comes from |
|---|---|---|
| "How much is the bag?" | `get_price` | `PRICES` in `catalog.py` |
| "Is the hat available?" | `check_stock` | `STOCK` in `catalog.py` |
| "What can I buy under 1000 rupees?" | `items_under` | both, skipping sold-out items |
| "And the hat?" (follow-up) | picked from the chat so far | the history sent with each question |

## How it works

![Animated flow of one question through the agent](docs/flow.svg)

**Agent = model + harness + tools.**

| Part | Job | In this project |
|---|---|---|
| **Model** | decides whether a tool is needed and writes the answer. It cannot run code | `openai/gpt-oss-120b` on Groq |
| **Harness** | gives the rules, keeps the messages, runs the tools, decides when to stop | `agent.py` |
| **Tools** | get real facts | `tools.py` with `catalog.py` |

The same flow as a sequence diagram:

```mermaid
sequenceDiagram
    actor You
    participant App as app.py
    participant Agent as agent() loop
    participant Model as Groq model
    participant Tools as tools.py

    You->>App: How much is the bag?
    App->>Agent: question and history
    Agent->>Model: API call 1: rules, question, 3 tool descriptions
    Model-->>Agent: run get_price("bag")
    Agent->>Tools: get_price("bag")
    Tools-->>Agent: bag costs ₹1420.
    Agent->>Model: API call 2: same messages plus the tool result
    Model-->>Agent: The bag costs ₹1,420.
    Agent-->>App: answer
    App-->>You: shown in the chat
```

The model remembers nothing between calls, so the whole list of messages is sent every time.

## Safety rails

| Problem | What happens |
|---|---|
| An item the shop does not sell | the tool says so, no price is invented |
| The model asks for a tool that does not exist | it gets "No tool named ..." back, no crash |
| The model keeps asking for tools | the loop stops after 5 rounds with an apology |
| Groq fails (rate limit, network, bad key) | the chat shows a short message, details go to the terminal |

## Run it

You need Python 3.12 or newer and your own Groq key (free at console.groq.com). The key is never stored in this repository.

From the repository root:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # put your key after GROQ_API_KEY=
cd projects/04-smart-shop-assistant
python app.py
```

Open the address it prints.

**Note:** `app.py` starts with `share=True`, which also prints a **public link**. Anyone with that link can use the app, and their questions count against your Groq limits. Remove `share=True` to keep it on your machine only.

## Files

| File | Job | Steps |
|---|---|---|
| `catalog.py` | shop data: prices and stock | ① ② |
| `tools.py` | the three tools | ③ to ⑤ |
| `agent.py` | the agent with our own loop | ⑥ to ⑨ |
| `agent_prebuilt.py` | the same agent using LangChain's `create_agent` | ⑩ ⑪ |
| `app.py` | the chat screen | ⑫ to ⑭ |
| `test_agent.py` | tests with a fake model | ⑮ to ⑱ |
| `theme.py` | the look of the screen | ⑲ ⑳ |

The circled numbers are comments in the code, so you can read the files in order.

## Why there are two agent files

This is a learning project, so the same agent is built twice.

- `agent.py` shows how an agent works: ask the model, run the tools it asks for, send the results back, repeat.
- `agent_prebuilt.py` shows the usual way once that is understood: LangChain runs the loop.

Both offer `agent(question, history)`. To try the second one in the app, change the import in `app.py` to `from agent_prebuilt import agent`.

`agent_prebuilt.py` reuses `TOOLS`, `SYSTEM` and `MAX_ROUNDS` from `agent.py`, and importing `agent` also loads the key. Its `run_tools` and loop are not used there.

## Tests

```bash
cd projects/04-smart-shop-assistant
python -m pytest test_agent.py -v
```

Two tests. They never call Groq: a fake model returns replies written in advance, while the loop and tools are the real code. One checks that the requested tool runs and its result reaches the model. The other checks that the loop stops at the round limit.

## Follow the code yourself

While the app runs, the terminal prints numbered lines, `[1]` to `[9]`, at each handover between the agent, the model and the tools.

[`flow.html`](flow.html) is an interactive, animated sequence diagram with eight scenarios, the full API requests and responses and the source code. GitHub shows HTML as source, so download the file and open it in a browser.

## What I learned

- A model never runs a tool. It asks, and your code decides what happens.
- The docstring of a `@tool` function is what the model reads to choose it.
- LangChain can run the loop for you, but writing it once shows what it does.

## Limits

- Five made-up items, stored in the code. There is no database, cart or payment.
- Groq's free plan has per-minute limits. Under heavy use a request is retried or fails.
- The model words its answers differently each time.
- The chat was checked in Google Chrome only.
