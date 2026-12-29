"""Finding the passages that can answer a question: by meaning, by keywords, merged, then reranked.

It exists separately from storage so the way we search can improve without changing how documents are saved.
"""

# ⑱ Import the document type, the keyword ranker and the reranking model.
import os
import re
from functools import lru_cache

from langchain_core.documents import Document
from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder

# ⑲ Settings, chosen on the tune half of the test questions.
RERANKER = "cross-encoder/ms-marco-MiniLM-L6-v2"
# How many candidates are taken before reranking, and how many passages are sent to the model.
CANDIDATES = 25
SEND = 5
# The constant of reciprocal rank fusion: larger values flatten the difference between ranks.
RRF_K = 60
# Words that appear everywhere and would make unrelated text look like a keyword match.
STOP = set("a an and are as at be by can do does for from has have how i in is it its my of on or our that the their "
           "there this to was we what when where which who why will with you your".split())


# (68) Take the closest chunks from all of the user's documents.
def search(db, question, k=CANDIDATES):
    """What: returns up to k (chunk, distance) pairs from every stored PDF, closest first.

    Why: this is search by meaning. A smaller distance means closer in meaning.

    @param db: The user's collection, from rag.open_db
    @param question: The question the user asks
    @param k: How many closest chunks to return
    @return: A list of (chunk, distance) pairs, closest first
    """
    return db.similarity_search_with_score(question, k=k)


# (70) Break text into the words keyword search compares.
def tokens(text):
    """What: lower-cases and splits into words, keeping codes such as BS-4471 whole.

    Why: exact codes, names and numbers are what keyword search is for.

    @param text: Any text
    @return: A list of words without the very common ones
    """
    return [word for word in re.findall(r"[a-z0-9]+(?:[-_./@][a-z0-9]+)*", text.lower()) if word not in STOP]


# (71) Build the keyword index once for a given set of chunks.
@lru_cache(maxsize=32)
def _index(rows):
    """What: builds a BM25 index over the chunks.

    Why: building it for every question would be wasted work. The cache key is the chunks
    themselves, so adding or removing a document builds a new index by itself.

    @param rows: A tuple of (text, file, page)
    @return: The BM25 index
    """
    return BM25Okapi([tokens(f"{file} {text}") or [""] for text, file, _ in rows])


# (69) Rank all chunks by the words they share with the question.
def keyword_search(db, question, k=CANDIDATES):
    """What: returns up to k (chunk, score) pairs by BM25, best first.

    Why: meaning search can miss an exact code or name. A larger score is better.

    @param db: The user's collection
    @param question: The question the user asks
    @param k: How many chunks to return
    @return: A list of (chunk, score) pairs sharing at least one word with the question
    """
    stored = db.get(include=["documents", "metadatas"])
    rows = tuple((text, meta["file"], meta["page"]) for text, meta in zip(stored["documents"], stored["metadatas"]))
    wanted = tokens(question)
    if not rows or not wanted:
        return []
    scores = _index(rows).get_scores(wanted)
    order = sorted(range(len(rows)), key=scores.__getitem__, reverse=True)[:k]
    return [(Document(page_content=rows[i][0], metadata={"file": rows[i][1], "page": rows[i][2]}), float(scores[i]))
            for i in order if set(wanted) & set(tokens(f"{rows[i][1]} {rows[i][0]}"))]


# (72) Merge two ranked lists with reciprocal rank fusion.
def fuse(*rankings):
    """What: gives each chunk 1 / (60 + rank) from every list it appears in, and sorts by the total.

    Why: meaning and keyword scores cannot be added, but ranks can. A chunk both lists like comes first.

    @param rankings: Lists of (chunk, score) pairs, best first
    @return: A list of (chunk, fused score) pairs, best first
    """
    total, chunks = {}, {}
    for ranking in rankings:
        for rank, (doc, _) in enumerate(ranking, start=1):
            key = (doc.metadata["file"], doc.metadata["page"], doc.page_content)
            total[key] = total.get(key, 0) + 1 / (RRF_K + rank)
            chunks[key] = doc
    return [(chunks[key], total[key]) for key in sorted(total, key=total.get, reverse=True)]


# (74) Load the reranking model the first time it is needed.
@lru_cache(maxsize=1)
def _reranker():
    """What: loads the cross-encoder once.

    Why: it is only needed when a question is asked, so the app starts faster without it.

    @return: The model
    """
    return CrossEncoder(RERANKER)


# (84) Cohere's hosted reranker, used when RERANKER_PROVIDER=cohere. Not tried with a real key.
def cohere_scores(question, texts, client=None):
    """What: asks Cohere to score each passage against the question, shifted to the local model's scale.

    Why: an alternative reranker. Its scores run 0 to 1, so 0.1 is mapped to the cut-off used elsewhere.

    @param question: The question
    @param texts: Passage texts
    @param client: A ready client, used by tests
    @return: One score per passage, in the same order
    """
    if client is None:
        import cohere
        client = cohere.ClientV2(api_key=os.environ["COHERE_API_KEY"])
    scores = [0.0] * len(texts)
    for item in client.rerank(model="rerank-v3.5", query=question, documents=texts, top_n=len(texts)).results:
        scores[item.index] = item.relevance_score
    return [(score - 0.1) * 100 - 9 for score in scores]


# (73) Score question and passage together.
def rerank(question, candidates):
    """What: scores each candidate by reading it together with the question, and sorts by that score.

    Why: this is slower than comparing two vectors but far better at judging whether a passage answers.
    Sorting uses only the score, so two equal scores cannot crash it.

    @param question: The question
    @param candidates: A list of (chunk, score) pairs
    @return: A list of (chunk, reranker score) pairs, best first. Larger is better
    """
    if not candidates:
        return []
    # The file name is included: it often carries the product or topic the question names.
    texts = [f"{doc.metadata['file']}: {doc.page_content}" for doc, _ in candidates]
    if os.getenv("RERANKER_PROVIDER") == "cohere":
        scores = cohere_scores(question, texts)
    else:
        scores = _reranker().predict([(question, text) for text in texts])
    ranked = [(doc, float(score)) for (doc, _), score in zip(candidates, scores)]
    return sorted(ranked, key=lambda pair: pair[1], reverse=True)
