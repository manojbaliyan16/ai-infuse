# AI Arena Clone: design

Status: the owner approved the first version on 2026-12-23. It was changed afterwards, after a real-API check and an architecture review, and the changes below are waiting for the owner's confirmation. Not committed.

Changes after approval: (1) the models now get a shared neutral system prompt, where the approved version said none; (2) a warning appears when an answer names its maker; (3) the daily capacity is about 100 battles, not about 50, because Groq's limits are per model; (4) each model gets its own reasoning-off setting. Name: the owner chose "AI Arena Clone" on 2026-12-24. The owner then asked for the build, which is taken as confirmation of these four changes. Project: `projects/03-arena-clone`.

## 1. Goal

Type one prompt, get answers from two real Groq models shown side by side with the model names hidden, vote for the better one, then see which model wrote which answer and a running head-to-head score.

## 2. Decisions already made (with the owner)

| Decision | Choice |
|----------|--------|
| Core idea | Blind battle, then reveal, with a running score |
| Models | Real Groq models only. Fake models exist only inside automated tests |
| Pair | Fixed: `openai/gpt-oss-120b` vs `qwen/qwen3.8-27b` (both listed by the owner's key on 2026-12-23, 131072 context) |
| Scoring | Head-to-head, no Elo (two models only) |
| Storage | Local SQLite file, git-ignored |
| UI | Gradio, same Studio look as project 02 (copied, not imported) |
| Scope | Single-turn prompts, one local user, no hosting, no accounts |

## 3. How a battle works

1. The user types a prompt and presses Battle.
2. The app checks both pair models are in the key's model list. If one is missing it says which one and stops.
3. A random choice decides which model is shown as A and which as B. The choice is saved with the battle.
4. Both models get the same prompt, the same neutral system prompt and the same answer cap, in parallel (two threads). The system prompt asks them not to name their maker or model. Each model also gets the one setting that turns its reasoning text off (`include_reasoning=false` with `reasoning_effort=low` for gpt-oss, `reasoning_effort=none` for Qwen). The models' own settings differ because Groq's parameters differ, but what the voter sees is treated the same.
5. Each answer is cleaned: reasoning text (`<think>...</think>`) is removed and whitespace is trimmed. In a real check on 2026-12-23 neither model returned reasoning with the settings above, so this step is a safety net. An answer that is empty after cleaning voids the battle.
6. The battle is saved on the server (id, prompt, models in A and B order, both answers, status `pending`). The browser receives only the battle id and the two answers.
7. The user votes: A, B, Tie or Both bad. The server records the vote once for that battle id.
8. The page reveals the names and shows the scoreboard.

If either model fails (rate limit, not found, timeout, empty answer), the battle is marked `void`, no vote is possible, and the page says which step failed in plain words. Nothing is counted.

## 4. Scoring

Pure function over the saved votes. For each model: wins, ties, "both bad" count, decisive votes (wins plus losses), win rate among decisive votes, and a 95 percent Wilson interval around it. Ties and "both bad" are shown but do not change the win rate. Below 20 decisive votes the page says "Too few votes to call a winner". The page says the score is one person's votes.

## 5. Modules (all in `projects/03-arena-clone/`)

| File | Job | Depends on |
|------|-----|------------|
| `config.py` | the pair, labels, per-model reasoning settings, shared system prompt, caps, database path | nothing |
| `models.py` | `AppError`, `Answer`, `Battle`, `Standing` dataclasses | nothing |
| `clean.py` | strip reasoning text from an answer | nothing |
| `leak.py` | spot an answer that names its maker | nothing |
| `scoring.py` | `standings(votes, pair)`, Wilson interval, `verdict` | nothing |
| `store.py` | SQLite: `create_battle`, `record_vote` (once, one transaction), `get_battle`, `all_votes`; a new connection for every call | sqlite3 |
| `groq_client.py` | `list_models`, `ask(model, prompt, key)`, fixed error messages, rate-limit headers | openai SDK |
| `arena.py` | `start_battle`, `cast_vote`: the orchestration, with injected `ask`, `list_models` and random choice | the above |
| `view.py` | HTML for answers, notices, reveal, scoreboard, errors (all text escaped) | models |
| `handlers.py` | the functions the buttons call, with every outcome turned into HTML | arena, view |
| `ui.py`, `app.py`, `arena_css.py` | the Gradio page and its Arena rules | handlers |
| `theme.py`, `tokens.py` | the Studio look, copied unchanged from project 02 | nothing |

Every module except `groq_client.py`, `ui.py` and `handlers.py` is plain Python that tests can call directly. `groq_client.py` is tested with a fake client.

## 6. Data

```
battles(id TEXT PRIMARY KEY, created_at TEXT, prompt TEXT, model_a TEXT, model_b TEXT,
        answer_a TEXT, answer_b TEXT, status TEXT)        -- pending | voted | void
votes(battle_id TEXT PRIMARY KEY REFERENCES battles(id), choice TEXT, voted_at TEXT)  -- a | b | tie | both_bad
```

`votes.battle_id` is the primary key, so a second vote on one battle is refused by the database itself.

## 7. Safety and honesty rules

- The page and the browser never receive model names before the vote (tested across every output and the page config).
- A vote carries only the battle id and the choice. The server decides which model each choice means.
- The Groq key comes from `GROQ_API_KEY` in `.env`, or from a key box. It is never saved, logged or shown. Provider errors are mapped to fixed messages because SDK errors can echo a key.
- Prompts and answers are stored locally in the database file, which is git-ignored.
- Known limit: a model may name itself in its answer. A real check on 2026-12-23 showed both models do this when asked who made them ("OpenAI", "Alibaba"). The shared system prompt reduces it, a detector warns on the page when an answer names its maker, and the README says that style can also give a model away.
- Daily limit: Groq's limits are per model (a real check on 2026-12-23 showed 100 requests a day and 8,000 tokens a minute for each). A battle uses one request on each model, so about 100 battles a day. The page shows "battles left today", the lower of the two models' requests left, read from Groq's response headers, not a guessed count.
- The scoreboard appears only after a vote, so no model name is on the page before it.

## 8. Tests (written first, each seen failing)

1. End to end through the real Gradio app with a fake `ask`: start a battle, check no model name appears anywhere, vote, check the reveal and the scoreboard.
2. A second vote on the same battle is refused. A vote on an unknown battle id is refused.
3. A failing model voids the battle and stores no vote. A missing pair model is reported by name.
4. Cleaning removes reasoning text and keeps the answer.
5. Scoring gives exact numbers for a hand-worked vote list, and the interval is correct for known inputs.
6. The A and B order is random but saved, so a vote maps to the right model both ways.
7. Deliberate breaks (as in project 02), for example names leaking before the vote, double voting allowed, the swap not saved.

Real checks at the end, by hand, a small number of requests: one real battle with both real models, looking at both answers, the reveal and the scoreboard.

## 9. Out of scope

Multi-turn chat, more than two models, Elo or Bradley-Terry, accounts, hosting, vote export. 

## 10. Open questions for the owner

1. Key from `.env` by default, with the key box as an override: YES. `.env` is never pushed; the README and `.env.example` say the key has to be generated at console.groq.com.
2. Answer length cap of 700 tokens: YES (the owner confirmed). In the real check the two short answers used 49 and 69 tokens.
