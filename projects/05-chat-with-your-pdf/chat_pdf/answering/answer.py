"""Turning the passages found into an answer with citations.

It exists to make sure the model answers only from the user's documents and says where each fact is.
"""

# (54) Import the prompt template and the search over the user's documents.
import os
import re

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate

from chat_pdf.answering.search import CANDIDATES, SEND, fuse, keyword_search, rerank, search

# (55) Settings and the prompt.
# How passages are chosen: "rerank" (best on the test questions), "hybrid" or "meaning".
RETRIEVAL = os.getenv("RETRIEVAL", "rerank")
# Passages with a reranker score at or below this are unrelated. On the tune questions, answerable ones
# scored -7.7 or more and unanswerable ones -10.5 or less.
MIN_SCORE = -9.0
# The distance cut-off for the two methods without a reranker (smaller distance is closer).
MAX_DISTANCE = 1.65
# The most text sent for a summary, in characters.
SUMMARY_CHARS = 12000
SUMMARY = re.compile(r"\b(summar\w*|overview|main points|key points|gist)\b|what (is|are) (this|these|the) (document|file|pdf)s? about", re.I)
COMPARE = re.compile(r"\b(compare|comparison|difference|differ|versus|vs)\b", re.I)
NOT_FOUND = "I couldn't find that in your documents."
# The most earlier messages sent to the model when rewriting a follow-up.
MAX_HISTORY = 6

PROMPT = ChatPromptTemplate.from_template(
    "Answer the question using only the context below. Name the file and page for each fact. "
    "If documents disagree, say what each one states. "
    f"If the answer is not in the context, reply exactly: {NOT_FOUND}\n\n"
    "Context:\n{context}\n\nQuestion: {question}"
)

# (56) The instruction for rewriting a follow-up into a full question.
FOLLOWUP_PROMPT = ChatPromptTemplate.from_template(
    "Rewrite the follow-up question to be a standalone question that makes sense on its own. "
    "Reply with only the rewritten question.\n\n"
    "Conversation:\n{conversation}\n\nFollow-up: {question}"
)

# (57) Label each passage with its file and page, so the model can cite them.
def build_context(matches):
    """What: returns a string of the closest chunks from all of the user's documents.
    
    Why: the answer must be based on these chunks.

    @param matches: List of (chunk, distance) pairs, as returned by search
    @return: One text with a line per chunk, labelled with file and page
    """
    context = []
    for match in matches:
        chunk = match[0]
        metadata = chunk.metadata
        file = metadata['file']
        page = metadata['page']
        text = chunk.page_content
        context.append(f"[{file}, page {page}] {text}")
    return "\n".join(context)

# (58) Turn a follow-up into a question that can be searched on its own.
def standalone_question(question, history, llm):
    """What: returns a rewritten question that stands alone, using the chat history.
    
    Why: the model needs a complete question to search the documents.
    
    @param question: The question the user asked
    @param history: Earlier messages, a list of {"role", "content"} dictionaries
    @param llm: The language model to use
    @return: The rewritten question
    """
    if not history:
        return question
    lines = [f"{message['role']}: {message['content']}" for message in history[-MAX_HISTORY:]]
    conversation = "\n".join(lines)
    reply = (FOLLOWUP_PROMPT | llm).invoke({"conversation": conversation, "question": question})
    return reply.content.strip()


# (59) Recognise a refusal however the model punctuates it.
def is_refusal(text):
    """What: compares the reply with NOT_FOUND, ignoring apostrophe style, spacing and Markdown.

    Why: models often write a curly apostrophe, and a refusal must never light up a page.

    @param text: The model's finished reply
    @return: True if the reply is the not-found message
    """
    def plain(value):
        """What: simplifies one string. Why: both sides must be treated the same way.

        @param value: Any text
        @return: Lower-case words separated by single spaces
        """
        value = value.replace("\u2019", "'").lower()
        return " ".join(re.sub(r"[*_`\"\u201c\u201d.]", "", value).split())

    return plain(text) == plain(NOT_FOUND)


# (60) Find the stored files a question names.
def named_files(files, question):
    """What: returns the files whose name words all appear in the question.

    Why: "summarise the staff manual" or "compare shop_policy and birch_electronics" is about certain files.

    @param files: The stored file names
    @param question: The question
    @return: The matching file names
    """
    words = set(re.findall(r"[a-z0-9]+", question.lower()))
    return [f for f in files if set(re.findall(r"[a-z0-9]+", f.lower())) - {"pdf"} <= words]


# (61) Gather text from whole files for a summary.
def whole_files(db, files):
    """What: returns chunks spread evenly over the chosen files, up to SUMMARY_CHARS.

    Why: a summary needs the whole document, not the five passages closest to the word "summarise".

    @param db: The user's collection
    @param files: The files to cover
    @return: A list of (chunk, score) pairs in reading order
    """
    stored = db.get(include=["documents", "metadatas"])
    rows = sorted((meta["file"], meta["page"], i, text) for i, (text, meta) in
                  enumerate(zip(stored["documents"], stored["metadatas"])) if meta["file"] in files)
    total = sum(len(row[3]) for row in rows)
    step = max(1, -(-total // SUMMARY_CHARS))
    return [(Document(page_content=text, metadata={"file": file, "page": page}), 0.0) for file, page, _, text in rows[::step]]


# (62) Rank the passages for an ordinary question by the chosen method.
def ranked(db, question, method):
    """What: returns the passages judged relevant by meaning, hybrid or reranked search.

    Why: all three are kept, so their scores can be compared on the test questions.

    @param db: The user's collection
    @param question: The question
    @param method: "meaning", "hybrid" or "rerank"
    @return: A list of (chunk, score) pairs, best first
    """
    by_meaning = search(db, question)
    close = [(doc, score) for doc, score in by_meaning if score < MAX_DISTANCE]
    if method == "meaning":
        return close
    merged = fuse(by_meaning, keyword_search(db, question))[:CANDIDATES]
    if method == "hybrid":
        # Keyword matches alone must not let an unrelated question through.
        return merged if close else []
    return [(doc, score) for doc, score in rerank(question, merged) if score > MIN_SCORE]


# (63) Decide which passages the model gets to see.
def retrieve(db, question, method=None):
    """What: picks the passages for a question: whole files for a summary, some from each file for a
    comparison, otherwise the best few.

    Why: one place for this choice, so the app and the evaluation measure the same thing.

    @param db: The database to search in
    @param question: The question to answer
    @param method: "meaning", "hybrid" or "rerank". The setting RETRIEVAL when not given
    @return: A list of (chunk, score) pairs, possibly empty
    """
    method = method or RETRIEVAL
    stored = db.get(include=["metadatas"])["metadatas"]
    named = named_files(sorted({meta["file"] for meta in stored}), question)
    if stored and SUMMARY.search(question):
        return whole_files(db, named or {meta["file"] for meta in stored})
    found = ranked(db, question, method)
    if COMPARE.search(question) and len(named) > 1:
        # Two from each named file, so one file cannot take every place.
        merged = fuse(search(db, question, k=200), keyword_search(db, question, k=200))
        return [pair for f in named for pair in rerank(question, [m for m in merged if m[0].metadata["file"] == f])[:2]]
    return found[:SEND]


# (64) The instructions for the two query techniques.
HYDE_PROMPT = ChatPromptTemplate.from_template(
    "Write a short passage, as it might appear in a document, that answers the question. "
    "Invent plausible details if you must. Reply with only the passage.\n\nQuestion: {question}")
STEP_BACK_PROMPT = ChatPromptTemplate.from_template(
    "Restate the question as one broader, more general question. Reply with only that question.\n\nQuestion: {question}")


# (65) Search with help from the model: HyDE or step-back.
def retrieve_with(db, question, llm, technique):
    """What: picks passages with an extra model call before searching.

    Why: "hyde" searches with an imagined answer, which often reads more like the document than the question
    does. "step-back" also searches a broader question. Both are reranked against the real question,
    so the invented text never decides what is relevant.

    @param db: The database to search in
    @param question: The real question
    @param llm: The language model
    @param technique: "none", "hyde" or "step-back"
    @return: A list of (chunk, score) pairs
    """
    if technique not in ("hyde", "step-back"):
        return retrieve(db, question)
    prompt = HYDE_PROMPT if technique == "hyde" else STEP_BACK_PROMPT
    other = (prompt | llm).invoke({"question": question}).content.strip()
    merged = fuse(search(db, question), keyword_search(db, question), search(db, other), keyword_search(db, other))
    return [(doc, score) for doc, score in rerank(question, merged[:CANDIDATES]) if score > MIN_SCORE][:SEND]


# (66) Search, keep the close matches, and pass the model's answer on as it is written.
def stream_answer(db, question, llm, technique="none", facts=()):
    """What: yields {"answer": text so far, "sources": [...]} while the model writes.

    Why: waiting two seconds in silence feels broken. Sources are given only at the end, and none
    for a refusal, so the screen never shows a page for a non-answer.

    @param db: The database to search in
    @param question: The question to answer
    @param llm: The language model to use
    @return: A generator of dictionaries with the answer and the sources
    """
    close = retrieve_with(db, question, llm, technique)
    if not close and not facts:
        yield {"answer": NOT_FOUND, "sources": []}
        return

    text = ""
    context = build_context(close)
    if facts:
        context += "\nRelationships found in the documents:\n" + "\n".join(f["line"] for f in facts)
    for piece in (PROMPT | llm).stream({"context": context, "question": question}):
        text += piece.content
        yield {"answer": text, "sources": []}

    sources = [
        {"file": doc.metadata["file"], "page": doc.metadata["page"], "text": doc.page_content}
        for doc, _ in close
    ] + [{"file": f["file"], "page": f["page"], "text": f["text"]} for f in facts]
    yield {"answer": text, "sources": [] if is_refusal(text) else sources}


# (67) The same flow for callers that only want the finished answer.
def answer_question(db, question, llm):
    """What: runs stream_answer to the end and returns its last result.

    Why: tests and scripts want one value.

    @param db: The database to search in
    @param question: The question to answer
    @param llm: The language model to use
    @return: A dictionary {"answer": text, "sources": [{"file", "page", "text"}]}
    """
    result = None
    for result in stream_answer(db, question, llm):
        pass
    return result
