# 01 - First LLM call

The smallest useful AI program: send a conversation to a model and print the reply.

## Run

```bash
python projects/01-first-llm-call/main.py
```

## What it shows

- Calling an LLM through the OpenAI-compatible API, pointed at Groq with `base_url`
- The `system`, `user` and `assistant` message roles
- Why the model has no memory: the whole conversation is sent on every call
- Keeping the API key in `.env`, never in code

## Takeaway

An LLM call is one HTTP request. Everything later (summarizers, RAG, agents) is built on this call.
