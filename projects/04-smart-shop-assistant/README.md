# Smart Shop Assistant

A chat assistant for a small shop, built as an **AI agent** with LangChain and Groq. Ask about a price, the stock or what fits your budget. Every number comes from the shop's own data through tools, not from the model's memory.

**View in your browser:**

- [How the agent works](https://manojbaliyan16.github.io/ai-infuse/projects/04-smart-shop-assistant/docs/how_the_agent_works.html): tools, the loop and memory, with small clickable demos.
- [The whole flow](https://manojbaliyan16.github.io/ai-infuse/projects/04-smart-shop-assistant/docs/flow.html): an animated sequence diagram with eight scenarios, the full API requests and responses and the source code.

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
| **Harness** | gives the rules, keeps the messages, runs the tools, decides when to stop | `shop_assistant/agents/agent.py` |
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

Open the address it prints. Without a key, the app stops with a short message telling you where to put it.

**Note:** `app.py` starts with `share=True`, which also prints a **public link**. Anyone with that link can use the app, and their questions count against your Groq limits. Remove `share=True` to keep it on your machine only.

## Files

| File | Job | Steps |
|---|---|---|
| `shop_assistant/shop/catalog.py` | shop data: prices and stock | ① ② |
| `shop_assistant/agents/tools.py` | the three tools | ③ to ⑤ |
| `shop_assistant/agents/agent.py` | the agent with our own loop | ⑥ to ⑨ |
| `shop_assistant/agents/agent_prebuilt.py` | the same agent using LangChain's `create_agent` | ⑩ ⑪ |
| `app.py` | the chat screen and the key check | ⑫ to ⑭, ㉑ |
| `tests/test_agent.py` | tests with a fake model | ⑮ to ⑱ |
| `shop_assistant/screen/theme.py` | the look of the screen | ⑲ ⑳ |

The circled numbers are comments in the code, so you can read the files in order.

## Why there are two agent files

This is a learning project, so the same agent is built twice.

- `agent.py` shows how an agent works: ask the model, run the tools it asks for, send the results back, repeat.
- `agent_prebuilt.py` shows the usual way once that is understood: LangChain runs the loop.

Both offer `agent(question, history)`. To try the second one in the app, change the import in `app.py` to `from shop_assistant.agents.agent_prebuilt import agent`.

`agent_prebuilt.py` reuses `TOOLS`, `SYSTEM` and `MAX_ROUNDS` from `agent.py`, and importing `agent` also loads the key. Its `run_tools` and loop are not used there.

## Tests

```bash
cd projects/04-smart-shop-assistant
python -m pytest tests/test_agent.py -v
```

Two tests. They never call Groq: a fake model returns replies written in advance, while the loop and tools are the real code. One checks that the requested tool runs and its result reaches the model. The other checks that the loop stops at the round limit.

## Follow the code yourself

While the app runs, the terminal prints numbered lines, `[1]` to `[9]`, at each handover between the agent, the model and the tools.

## What this project teaches

### What an agent is

A model on its own only writes text. An agent is that model plus code that can act on what it writes: **model + harness + tools**.

- **The model** reads the messages and decides: answer now, or ask for a tool.
- **The harness** is the code around it. It offers the tools, runs them, keeps the messages and decides when to stop.
- **The tools** are ordinary Python functions that fetch facts the model does not have.

### Why tools are needed

- The model does not know this shop's prices or stock. Without tools it could only guess.
- With tools, every number comes from `catalog.py`.
- A new ability is a new function added to the `TOOLS` list. The loop does not change.

### Who chooses the tool

**The model chooses, not the programmer.** The code never says "for a price question, call `get_price`". It hands over the list of tools with every call, and the model picks by reading each tool's name, description and input types.

| Question | What the model picks |
|---|---|
| "How much is the bag?" | `get_price` |
| "Is the hat available?" | `check_stock` |
| "Hi!" | no tool, it just replies |

- It can pick several tools for one question, together or one after another.
- So the docstring of a `@tool` function matters: it is what the model reads to make the choice.
- The model can only choose from the tools you offer.
- You can force a choice when you need to, with `bind_tools(TOOLS, tool_choice="get_price")`, or `tool_choice="any"` to require some tool. This project leaves the choice to the model.

### How a tool call works

1. The model replies with a request: a tool name and its arguments. Nothing has run yet.
2. The harness finds the function by that name in `TOOLS_BY_NAME`.
3. The harness runs it on your machine.
4. The result goes back as a `ToolMessage` carrying the same id as the request.

### Why there is a loop

One model call is often not enough. The first call may only return a tool request, and the answer comes after the model has seen the result.

1. Send the messages to the model.
2. If it asks for tools, run them, add the results and go back to step 1.
3. If it replies in words, stop.

The number of rounds is not known in advance, which is why it is a loop and not a fixed two calls. A limit of 5 rounds stops it from running forever.

### Memory

The model remembers nothing between calls. The harness sends the whole list of messages every time: the rules, the chat history, the question and the tool results. That is how "And the hat?" makes sense.

### Building and testing

- LangChain's `@tool` builds the tool description from the function, and `bind_tools` sends it to the model.
- `create_agent` runs the same loop for you. Writing it once shows what it does.
- A fake model lets you test the loop and tools without a key or internet.
- Failures are part of the design: unknown items, unknown tools, endless loops and API errors all have an answer.
