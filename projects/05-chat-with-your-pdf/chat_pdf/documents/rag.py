"""The retrieval steps of Receipts, as functions.

It exists so the screen (app.py) can call these steps, and so they can be tested without a browser.
"""

# ⑤ Import file paths, hashing, the PDF reader, the text splitter, the vector store and the embedding model.
import hashlib
import os
from functools import lru_cache
from pathlib import Path

from pypdf import PdfReader
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

from chat_pdf import ROOT
from chat_pdf.documents import chunking
from chat_pdf.documents import stores


# ⑧ Settings. The model loads once, when the file is imported, and is reused for every PDF.
DEFAULT_MODEL, DEFAULT_CHUNKING = "minilm", "recursive"
# The settings for this run. Changing one gives each user a separate collection, filled from their kept PDFs.
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", DEFAULT_MODEL) #setting embedding model as minilm
CHUNKING = os.getenv("CHUNKING", DEFAULT_CHUNKING) #setting chunking as recursive
# chroma, qdrant, pinecone or weaviate. Changing it starts empty, then refills from the kept PDFs.
VECTOR_DB = os.getenv("VECTOR_DB", "chroma") #setting vector database as chroma


# ⑨ Load an embedding model by its short name.
@lru_cache(maxsize=None)
def get_embeddings(name):
    """What: returns the embedding model for "minilm", "bge" or "openai", loading each only once.

    Why: the models can be compared, and one that is not used is never loaded.

    @param name: "minilm", "bge" or "openai"
    @return: The LangChain embeddings object
    """
    if name == "openai":
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(model="text-embedding-3-small")
    if name == "bge":
        # This model expects an instruction in front of a question, but not in front of a document.
        return HuggingFaceEmbeddings(model_name="BAAI/bge-small-en-v1.5", encode_kwargs={"normalize_embeddings": True},
                                     query_encode_kwargs={"normalize_embeddings": True,
                                                          "prompt": "Represent this sentence for searching relevant passages: "})
    if name == "minilm":
        return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    raise ValueError(f"EMBEDDING_MODEL must be minilm, bge or openai. It is '{name}'.")


# The small default model, also used for marking lines on a page.
embeddings = get_embeddings("minilm")
# The database is saved in this folder, so it survives a restart.
DB_DIR = os.getenv("CHAT_DB_DIR") or str(ROOT / "chroma_db") # as CHAT_DB_DIR is not set, it will use chroma_db folder inside the project directory
# Starting values from the class, in characters. To be measured on test questions.
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100
# How many chunks to add to the database in one call.
BATCH_SIZE = 1000
# The longest PDF accepted, so one upload cannot tie up the app.
MAX_PAGES = 1000
# PDFs often store "fi" or "fl" as one joined character, which keyword search would miss.
LIGATURES = str.maketrans({
    "\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi",
    "\ufb04": "ffl", "\ufb05": "st", "\ufb06": "st",
})


# ㊼ Turn one PDF into chunks that remember their file and page.
def load_chunks(pdf_path, strategy=None, size=None, overlap=None):
    """What: reads a PDF and cuts each page into chunks of {"text", "file", "page"}.

    Why: search works on small pieces, and an answer must be able to cite its file and page.

    @param pdf_path: Path of the PDF file to read
    @param strategy: fixed, recursive, semantic or structure. The setting CHUNKING when not given
    @param size: Characters per chunk. CHUNK_SIZE when not given
    @param overlap: Characters repeated between chunks. CHUNK_OVERLAP when not given
    @return: A list of {"text", "file", "page"} chunks
    """
    reader = PdfReader(pdf_path)
    # ㊽ Refuse very long PDFs before doing any slow work.
    if len(reader.pages) > MAX_PAGES:
        raise ValueError(f"PDF has {len(reader.pages)} pages, which exceeds the limit of {MAX_PAGES}")
    strategy, size = strategy or CHUNKING, size or CHUNK_SIZE
    overlap = CHUNK_OVERLAP if overlap is None else overlap
    if strategy not in chunking.STRATEGIES:
        raise ValueError(f"CHUNKING must be one of {', '.join(chunking.STRATEGIES)}. It is '{strategy}'.")
    chunks = []

    # ㊾ Go through the pages (people count from 1) and split each one.
    for num, page in enumerate(reader.pages, start=1):
        text = page.extract_text().translate(LIGATURES)
        if strategy == "fixed":
            pieces = chunking.fixed(text, size, overlap)
        elif strategy == "semantic":
            pieces = chunking.semantic(text, size, get_embeddings("minilm"))
        elif strategy == "structure":
            pieces = chunking.structure(page, text, size, overlap)
        else:
            pieces = chunking.recursive(text, size, overlap)
        for piece in pieces:
            chunks.append({"text": piece, "file": Path(pdf_path).name, "page": num})

    return chunks


# ㊴ Open the saved collection that belongs to one user.
def open_db(user_id, folder=DB_DIR):
    """What: opens the saved Chroma collection of one user, creating it the first time.

    Why: all of a user's PDFs must be searched together, and never another user's.

    @param user_id: A long random id that identifies the user
    @param folder: Folder where the database is saved
    @return: The user's Chroma collection
    """
    name = "user-" + hashlib.sha256(user_id.encode()).hexdigest()[:32] + collection_suffix()
    return open_collection(name, folder)


# ㊵ Keep different settings apart.
def collection_suffix():
    """What: returns an ending for the collection name when the settings are not the defaults.

    Why: vectors from different models or chunking must never share a collection.

    @return: Text to add, empty for the defaults
    """
    if (EMBEDDING_MODEL, CHUNKING) == (DEFAULT_MODEL, DEFAULT_CHUNKING):
        return ""
    return f"-{EMBEDDING_MODEL}-{CHUNKING}"


# ㊶ Open a collection in the chosen database.
def open_collection(name, folder):
    """What: opens the collection in Chroma, or in the store named by VECTOR_DB.

    Why: the rest of the app uses the same calls on all of them.

    @param name: Collection name
    @param folder: Database folder
    @return: The collection
    """
    model = get_embeddings(EMBEDDING_MODEL)
    if VECTOR_DB != "chroma":
        return stores.open_store(VECTOR_DB, name, model, folder)
    return Chroma(collection_name=name, embedding_function=model, persist_directory=folder)


# (88) Remove one document from a collection.
def delete_pdf(db, file):
    """What: removes every chunk of one file from the collection.

    Why: a user must be able to remove a document, and a re-upload must not leave old chunks.

    @param db: The user's Chroma collection, from open_db
    @param file: Name of the stored file, for example shop_policy.pdf
    """
    ids = db.get(where={"file": file})["ids"]
    if ids:
        db.delete(ids=ids)


# ㊻ Add one PDF to a collection, next to the ones already there.
def add_pdf(db, pdf_path):
    """What: turns a PDF into chunks, embeds them, saves them and returns how many.

    Why: this is how a new document joins the ones already there instead of replacing them.

    @param db: The user's Chroma collection, from open_db
    @param pdf_path: Path of the PDF file to read
    @return: The number of chunks saved
    """
    chunks = load_chunks(pdf_path)
    if not chunks:
        raise ValueError("No readable text in this PDF. It is probably a scanned image.")

    # (51) Note the old chunks of this file, but keep them until the new ones are saved.
    file = chunks[0]["file"]
    old_ids = db.get(where={"file": file})["ids"]
    # A code made from the content: changed text gets new ids, the same text keeps its ids.
    version = hashlib.sha256(repr(chunks).encode()).hexdigest()[:8]
    new_ids = [f"{file}:{version}:{i}" for i in range(len(chunks))]

    # (52) Embed and save in batches, because a large PDF can exceed what one call accepts.
    try:
        for start in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[start:start + BATCH_SIZE]
            db.add_texts(
                [chunk["text"] for chunk in batch],
                metadatas=[{"file": file, "page": chunk["page"]} for chunk in batch],
                ids=new_ids[start:start + BATCH_SIZE],
            )
    except Exception:
        # A failure halfway: remove the new chunks already saved, so only the old version remains.
        unfinished = list(set(new_ids) - set(old_ids))
        if unfinished:
            db.delete(ids=unfinished)
        raise

    # (53) Everything is saved, so now remove the chunks that the new version no longer has.
    stale = list(set(old_ids) - set(new_ids))
    if stale:
        db.delete(ids=stale)
    return len(chunks)


# ㊷ List the documents in a collection.
def list_files(db):
    """What: returns the names of the files stored in the collection, sorted.

    Why: the screen has to show the user which documents are being searched.

    @param db: The user's Chroma collection, from open_db
    @return: The stored file names, sorted
    """
    return sorted({meta["file"] for meta in db.get(include=["metadatas"])["metadatas"]})
