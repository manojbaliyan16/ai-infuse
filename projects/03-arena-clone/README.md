# AI Arena Clone

Send one prompt to two real models, read both answers without knowing which model wrote which, vote for the better one, then see who wrote what and the score so far.

![AI Arena Clone demo](docs/demo.gif)

The demo was recorded from a real battle between the two real models.

## Why blind

A model's name changes how people judge its answer. Hiding the names makes the vote about the answer. Arena-style sites do this with many models and many voters. This is a small personal version: one fixed pair of models and one voter, you.

## What it does

- You type a prompt. The app sends the same prompt to `openai/gpt-oss-120b` and `qwen/qwen3.8-27b` through Groq's free API, at the same time.
- Which model is shown as Answer A is random for every battle, and the choice is saved.
- You vote: A is better, B is better, Tie or Both bad. Then the page reveals which model wrote which answer.
- The score is each model's win rate with a 95 percent interval. Ties and "Both bad" do not change the win rate. Until there are 20 decisive votes the page says "Too few votes to call a winner".

## Set up (you must generate your own Groq key)

The key is not in this repository, and it never will be. To run the app you create your own:

1. Make a free account at console.groq.com and create a key under API Keys.
2. In the repository root, copy `.env.example` to `.env` and put your key after `GROQ_API_KEY=`. The file `.env` is git-ignored.
3. Install the packages: `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
4. Start the app: `cd projects/03-arena-clone && python app.py`, then open the address it prints.

A key pasted into the "Use a different Groq key" box overrides `.env` for that battle. It is never saved or logged.

## Rules that keep the vote honest

- No model name is on the page before you vote. The scoreboard appears only after a vote.
- The server keeps each battle. Your vote sends only the battle id and your choice, and the server decides which model that choice means.
- A battle can be voted on once. A battle where a model failed counts for nothing.
- Both models get the same prompt, the same short system prompt (it asks them not to name their maker) and the same 700 token answer cap. Reasoning text is switched off for each model and stripped from the answer if it appears.

## Limits

- The blind can leak. A model can name itself in its answer, or be recognised by its style. The system prompt asks both not to name themselves, and the page warns you when an answer names its maker. Style cannot be hidden: in the real runs I checked, gpt-oss wrote some hyphens as a special non-breaking character and Qwen did not.
- One voter means the score shows your taste, not a general ranking. With few votes the interval is wide.
- Groq's free limits are per model. On the account used to build this (checked 2026-12-23) each model allowed 100 requests a day and 8,000 tokens a minute. A battle uses one request on each model, so about 100 battles a day. Your account may differ. The page shows the battles left today, read from Groq's response headers.
- The pair is fixed in `arena_clone/config.py`. If Groq removes a model, the app tells you which one is missing.
- Single-turn prompts only, up to 2000 characters. Prompts, answers and votes are saved in a local `arena.db` file, which is git-ignored.
- The visual and click-through checks used Google Chrome only.

## Folders

| Where | Job |
|---|---|
| `app.py` | start the app |
| `arena_clone/config.py`, `models.py` | settings and the data passed around |
| `arena_clone/battle/` | asking both models, cleaning answers, votes and scores |
| `arena_clone/screen/` | the Gradio page |
| `dev/`, `tests/` | developer scripts and tests |

## Tests

```bash
cd projects/03-arena-clone
python -m pytest
```

122 tests pass. They never call Groq: the model calls are replaced by fakes, and the app is also tested end to end through its real web interface. `dev/mutate.py` breaks the code in 18 deliberate ways, for example letting a second vote through or showing a model name before the vote, and a test catches every break. `dev/live_check.py` runs one real battle by hand, and `dev/make_demo_gif.py` records the GIF above from the running app.

The design and the build plan are in `../../docs/superpowers/`.
