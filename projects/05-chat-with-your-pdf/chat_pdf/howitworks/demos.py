"""The live demos of the "How it works" tab.

It exists so every idea behind the app can be tried, on your own documents.
"""

# (116) Import the numeric tools and the app's own search and chunking.
import html
import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from chat_pdf.documents import chunking
from chat_pdf.documents import rag
from chat_pdf.answering.answer import MIN_SCORE, build_context
from chat_pdf.answering.search import fuse, keyword_search, rerank, search

HERE = Path(__file__).parent


# (117) One ranked list as a table.
def table(title, pairs, unit):
    """What: formats the first five results of one method.

    Why: the methods are compared side by side.

    @param title: Name of the method
    @param pairs: List of (chunk, score)
    @param unit: What the score means
    @return: Markdown
    """
    rows = "\n".join(
        f"| {n} | {doc.metadata['file']} p{doc.metadata['page']} | {score:.3f} | "
        f"{' '.join(doc.page_content.split())[:70].replace('|', ' ')}... |"
        for n, (doc, score) in enumerate(pairs[:5], start=1))
    return f"#### {title}\n\n| # | where | {unit} | text |\n|---|---|---|---|\n{rows or '| | nothing | | |'}\n"


# (118) Walk one question through every step.
def walk_through(user_id, question, folder=rag.DB_DIR):
    """What: shows the question's vector, each search method, the reranked order and the prompt text.

    Why: this is the pipeline, including before and after reranking, on real data.

    @param user_id: The user's id
    @param question: The question to follow
    @param folder: Folder where the database is saved
    @return: Markdown
    """
    if not (question or "").strip():
        return "Type a question first."
    db = rag.open_db(user_id, folder) if user_id else None
    if not db or not rag.list_files(db):
        return "Upload a PDF on the main screen first, then reload this page."
    vector = rag.get_embeddings(rag.EMBEDDING_MODEL).embed_query(question)
    by_meaning, by_words = search(db, question), keyword_search(db, question)
    merged = fuse(by_meaning, by_words)[:25]
    reranked = rerank(question, merged)
    kept = [pair for pair in reranked if pair[1] > MIN_SCORE][:5]
    context = build_context(kept) if kept else "(nothing relevant: the model is not called)"
    return (f"**1. The question becomes {len(vector)} numbers.** The first eight: "
            f"`{', '.join(f'{v:.3f}' for v in vector[:8])}`\n\n**2. Three ways to search**\n\n"
            + table("Meaning (vector)", by_meaning, "distance, smaller is closer")
            + table("Keywords (BM25)", by_words, "score")
            + table("Merged (hybrid, RRF)", merged, "fused score")
            + f"\n**3. Before reranking** is the merged list above. **After reranking:**\n\n"
            + table("Reranked (cross-encoder)", reranked, "score")
            + f"\n**4. What goes into the prompt**\n\n```\n{context.replace('```', '')}\n```")


# (119) Similarity of any two sentences.
def similarity(first, second):
    """What: returns the cosine similarity of two texts with a plain reading of it.

    Why: trying pairs is the fastest way to understand what "similar" means to the model.

    @param first: One sentence
    @param second: Another sentence
    @return: Markdown
    """
    if not (first or "").strip() or not (second or "").strip():
        return "Type two sentences."
    a, b = rag.embeddings.embed_documents([first, second])
    score = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))
    reading = "very similar" if score > 0.7 else "related" if score > 0.3 else "barely related"
    return f"## {score:.2f}\n{reading} (-1 opposite, 1 identical)"


# (120) Draw sentences as points on a flat map.
def sentence_map(text):
    """What: squeezes each line's vector into two dimensions and draws them.

    Why: seeing related sentences land near each other makes "nearby vectors" concrete.

    @param text: One sentence per line
    @return: An SVG picture, with a note that flattening loses detail
    """
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()][:20]
    if len(lines) < 3:
        return "<p>Type at least three sentences, one per line.</p>"
    vectors = np.array(rag.embeddings.embed_documents(lines))
    centred = vectors - vectors.mean(axis=0)
    u, s, _ = np.linalg.svd(centred, full_matrices=False)
    points = u[:, :2] * s[:2]
    low, span = points.min(axis=0), np.ptp(points, axis=0) + 1e-9
    spots = 40 + (points - low) / span * np.array([520, 300])
    dots = "".join(
        f'<circle cx="{x:.0f}" cy="{y:.0f}" r="6" fill="#ffd23f"/><text x="{x + 9:.0f}" y="{y + 4:.0f}" '
        f'fill="currentColor" font-size="12">{n}</text>' for n, (x, y) in enumerate(spots, start=1))
    legend = "".join(f"<li>{html.escape(line)}</li>" for line in lines)
    return (f'<svg viewBox="0 0 600 380" style="width:100%;max-width:640px" role="img" aria-label="Map of sentences">{dots}</svg>'
            f"<ol>{legend}</ol><p>A flat map keeps only part of 384 dimensions, so distances are approximate.</p>")


# (121) Load the small set of word vectors once.
@lru_cache(maxsize=1)
def word_vectors():
    """What: reads the GloVe subset and scales each vector to length 1.

    Why: word arithmetic is best shown with word vectors, and only a few words are needed.

    @return: The words, and their vectors as a matrix
    """
    data = json.loads((HERE / "glove_words.json").read_text())
    matrix = np.array(list(data.values()))
    return list(data), matrix / np.linalg.norm(matrix, axis=1, keepdims=True)


# (122) king - man + woman.
def analogy(first, minus, plus):
    """What: computes first - minus + plus and returns the closest words.

    Why: it shows that directions between vectors can carry meaning.

    @param first: Starting word
    @param minus: Word to take away
    @param plus: Word to add
    @return: Markdown
    """
    words, matrix = word_vectors()
    asked = [(w or "").strip().lower() for w in (first, minus, plus)]
    missing = [w for w in asked if w not in words]
    if missing:
        return f"Not in the small word list: {', '.join(missing)}. Try: king, man, woman, paris, france, india, walking, walk, run."
    a, b, c = (matrix[words.index(w)] for w in asked)
    target = a - b + c
    scores = matrix @ (target / np.linalg.norm(target))
    best = [words[i] for i in np.argsort(-scores) if words[i] not in asked][:5]
    return (f"## {asked[0]} - {asked[1]} + {asked[2]} ≈ {best[0]}\nNext closest: {', '.join(best[1:])}. "
            f"Chosen from {len(words)} words (GloVe, 50 numbers each), leaving out the three you typed.")


# (123) Show how a strategy cuts a text.
def chunk_view(text, strategy, size, overlap):
    """What: cuts the text and lists the chunks with their count, average length and mid-word cuts.

    Why: the effect of each setting is easier to see than to describe.

    @param text: Any text
    @param strategy: fixed, recursive, semantic or structure
    @param size: Characters per chunk
    @param overlap: Characters repeated
    @return: Markdown
    """
    size, overlap = int(size), int(min(overlap, size - 1))
    if strategy == "structure":
        # Plain text has no font sizes, so headings are taken to be short lines without a full stop.
        sections = [""]
        for line in text.split("\n"):
            if line.strip() and len(line.strip()) < 40 and not line.strip().endswith(".") and sections[-1].strip():
                sections.append("")
            sections[-1] += line + "\n"
        pieces = [p for s in sections for p in chunking.recursive(s, size, overlap)]
    elif strategy == "semantic":
        pieces = chunking.semantic(text, size, rag.embeddings)
    else:
        pieces = getattr(chunking, strategy)(text, size, overlap)
    if not pieces:
        return "Type some text."
    words = set(re.findall(r"\w+", text))
    broken = sum(1 for p in pieces for w in (re.findall(r"\w+", p)[:1] + re.findall(r"\w+", p)[-1:]) if w not in words)
    blocks = "\n".join(f"**{n}** ({len(p)} characters)\n```\n{p.replace('```', '')}\n```" for n, p in enumerate(pieces[:30], 1))
    return f"**{len(pieces)} chunks, average {sum(map(len, pieces)) // len(pieces)} characters, {broken} cut inside a word**\n\n{blocks}"


# Text to try the chunker on. Paste your own over it.
SAMPLE_TEXT = (
    "Working hours\nThe office is open from 9 am to 6 pm, Monday to Friday. Core hours are 11 am to 4 pm.\n"
    "Annual leave\nFull-time employees receive 22 days of paid leave each year, earned month by month. "
    "Up to five unused days may be carried into the next year.\n"
    "Sick leave\nYou receive 12 days of paid sick leave each year. A medical note is needed only after three days in a row."
)
