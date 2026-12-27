# Receipts

**Ask your PDF. Get receipts.**

Ask your PDFs a question and **watch the page answer**: the reply names the file and page, and the lines it came from light up on the page itself. Built as **retrieval-augmented generation (RAG)** with LangChain, Chroma and Groq.

**View in your browser:**

- [How it works](https://manojbaliyan16.github.io/ai-infuse/projects/05-chat-with-your-pdf/docs/how_it_works.html): from why RAG exists to the running app: embeddings, chunking, vector databases, hybrid search, reranking and agents, each with a clickable demo.
- [Every call, with the code](https://manojbaliyan16.github.io/ai-infuse/projects/05-chat-with-your-pdf/docs/flow_player.html): an animated diagram of 56 calls with play, pause and speed, and the source line beside each one.

![Demo of the app answering two questions and highlighting the lines on the page](docs/demo.gif)

The demo was recorded from the real app with real model replies.

## What it does

| You do | The app does |
|---|---|
| Add up to 10 PDFs (20 MB, 700 pages each) | reads them, cuts them into passages and stores them per visitor |
| Ask a question | searches all of them and answers only from what it finds |
| Read the answer | shows the real page with the lines it used highlighted |
| Ask something your files do not cover | says it could not find it |
| Ask a follow-up | rewrites it into a full question first |
| "Summarise ..." or "compare A and B" | reads whole files, or takes passages from each |

There is also an agent mode, HyDE, step-back, a relationship graph, and a **How it works** page inside the app.

## How it works

```mermaid
sequenceDiagram
    actor You
    participant Web as Screen (web/)
    participant App as app.py
    participant Act as handlers.py
    participant Search as search.py
    participant Model as Language model

    You->>Web: ask a question
    Web->>App: POST /api/ask
    App->>Act: events(user, question, history)
    opt follow-up question
        Act->>Model: rewrite it as a full question
    end
    Act->>Search: meaning and keyword search, merge, rerank
    Search-->>Act: best passages, or none
    Act->>Model: passages and question
    Model-->>Web: answer, piece by piece
    Act-->>Web: file, page and boxes to highlight
    Web-->>You: the page lights up
```

| Step | Tool |
|---|---|
| Read PDFs and draw pages | `pypdf`, `pypdfium2` |
| Embeddings | `all-MiniLM-L6-v2`, runs on your machine |
| Vector database | Chroma (Qdrant, Pinecone and Weaviate can be selected) |
| Keyword search | BM25, merged with reciprocal rank fusion |
| Reranking | `ms-marco-MiniLM-L6-v2` cross-encoder |
| Model | Groq, OpenAI or Gemini, with your own key |

## How well it finds the right passage

On 26 test questions that were not used to choose any setting:

| Search | Right passage first | Unanswerable questions refused |
|---|---|---|
| By meaning only | 80% | 33% |
| Meaning and keywords, reranked | **95%** | **67%** |

The test documents are short and made up, so read these as a guide.

## Run it

You need Python 3.12 or newer and your own key (a free Groq key from console.groq.com works).

```bash
cd projects/05-chat-with-your-pdf
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # put your key after GROQ_API_KEY=
python app.py
```

Open the address it prints. The first run downloads the two small models.

`SHARE=1 python app.py` makes a **public link**. Visitors must then paste their own key, and documents of users away for 7 days are deleted.

## Folders

| Path | Job |
|---|---|
| `app.py` | the server: start here |
| `web/` | the screen |
| `chat_pdf/handlers.py` | what happens for each user action |
| `chat_pdf/documents/` | reading, chunking, storing, page pictures |
| `chat_pdf/answering/` | search, reranking, prompts, agent, model choice |
| `chat_pdf/howitworks/` | the How it works page |

The circled numbers are comments in the code, so you can follow it in order.

## Good to know

- Files stay on the machine that runs the app. Your question, recent messages and the matching passages are sent to your model provider.
- Scanned PDFs have no text to read and are refused with a message.
- Free model tiers have request limits. The app says so when you reach one.
- Pinecone, Weaviate, Cohere reranking, OpenAI embeddings and Gemini are written but have not been run with real keys.
