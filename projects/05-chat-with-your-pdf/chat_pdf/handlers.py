"""What happens when the user does something on the screen: upload, remove, ask.

It exists so every limit and error message can be tested without opening a browser.
"""

# (79) Import logging, file paths and the steps built so far.
import logging
from pathlib import Path

from chat_pdf.answering import graph
from chat_pdf.documents import housekeeping
from chat_pdf.documents import pages
from chat_pdf.documents import rag
from chat_pdf.answering.agent import stream_agent
from chat_pdf.answering.answer import is_refusal, standalone_question, stream_answer
from chat_pdf.answering.providers import get_llm

# (80) The limits for one user.
MAX_FILES = 10
MAX_MB = 20


# (81) Open a user's collection, filling it again if the settings changed.
def open_library(user_id, folder=rag.DB_DIR):
    """What: opens the collection for the current settings. An empty one is filled from the kept PDFs.

    Why: after changing the embedding model or chunking, users must not find their documents gone.

    @param user_id: A long random id that identifies the user
    @param folder: Folder where the database is saved
    @return: The collection
    """
    housekeeping.touch(pages.pdf_path(user_id, "x", folder).parent)
    db = rag.open_db(user_id, folder)
    if not rag.list_files(db):
        for path in sorted(pages.pdf_path(user_id, "x", folder).parent.glob("*.pdf")):
            rag.add_pdf(db, path)
    return db


# (82) Add the chosen PDFs one by one, so one bad file does not stop the others.
def upload(user_id, paths, folder=rag.DB_DIR):
    """What: stores each PDF and reports what happened to each one.

    Why: the user must know which files were added and why any were refused.

    @param user_id: A long random id that identifies the user
    @param paths: Paths of the uploaded PDF files
    @param folder: Folder where the database is saved
    @return: A message with one line per file, and the list of stored file names
    """
    db = open_library(user_id, folder)
    lines = []
    for path in paths or []:
        name = Path(path).name
        files = rag.list_files(db)
        # A file with a stored name replaces it, so it does not count as one more.
        if name not in files and len(files) >= MAX_FILES:
            lines.append(f"{name}: not added, the limit is {MAX_FILES} documents. Remove one first.")
        elif Path(path).stat().st_size > MAX_MB * 1024 * 1024:
            lines.append(f"{name}: not added, it is larger than {MAX_MB} MB.")
        elif housekeeping.disk_full(Path(path).stat().st_size, folder):
            lines.append(f"{name}: not added, the app's storage is full. Try again later.")
        else:
            try:
                count = rag.add_pdf(db, path)
                pages.keep_copy(user_id, path, folder)
                lines.append(f"{name}: added ({count} passages).")
            except ValueError as error:
                lines.append(f"{name}: not added. {error}")
            except Exception:
                logging.exception("Could not add %s", name)
                lines.append(f"{name}: not added. The file could not be read. Is it a valid PDF without a password?")
    return "\n".join(lines) or "No file chosen.", rag.list_files(db)


# (83) Remove one document.
def remove(user_id, file, folder=rag.DB_DIR):
    """What: deletes one of the user's documents.

    Why: users change their mind, and the limit needs a way to free a place.

    @param user_id: A long random id that identifies the user
    @param file: Name of the stored file, or nothing if none is chosen
    @param folder: Folder where the database is saved
    @return: A message, and the list of stored file names
    """
    db = open_library(user_id, folder)
    if not file:
        return "Choose a document to remove.", rag.list_files(db)
    rag.delete_pdf(db, file)
    pages.delete_copy(user_id, file, folder)
    return f"{file}: removed.", rag.list_files(db)


# (84) Say which lines of which pages an answer rests on.
def cited(user_id, reply, sources, folder=rag.DB_DIR):
    """What: for up to four cited pages, returns the file, page and boxes around the matching lines.

    Why: the screen draws the page itself and needs positions, not ready-made HTML.

    @param user_id: A long random id that identifies the user
    @param reply: The finished answer
    @param sources: List of {"file", "page", "text"} sent to the model
    @param folder: Folder where the database is saved
    @return: A list of {"file", "page", "boxes"}
    """
    if not sources:
        return []
    marked = {}
    for file, page, sentence in pages.best_sentences(reply, sources):
        marked.setdefault((file, page), []).append(sentence)
    # When no line is close enough, still offer the pages the model was given.
    if not marked:
        marked = {(s["file"], s["page"]): [] for s in sources}
    result = []
    for (file, page), sentences in list(marked.items())[:4]:
        try:
            boxes = pages.page_view(pages.pdf_path(user_id, file, folder), page, sentences)[1]
        except Exception:
            logging.warning("No page picture for %s page %s", file, page)
            boxes = []
        result.append({"file": file, "page": page, "boxes": boxes})
    return result


# (85) Answer one question as it is written, turning every failure into a readable message.
def events(user_id, question, llm=None, folder=rag.DB_DIR, history=None, api_key=None,
           mode="standard", technique="none", use_graph=False):
    """What: yields {"answer", "steps"} while the model writes, then one with "done" and its "sources".

    Why: the screen must never show a crash for an empty box, no documents, a missing key or a model error.

    @param user_id: A long random id that identifies the user
    @param question: The question the user typed
    @param llm: The language model to use, or nothing to choose one from the key
    @param folder: Folder where the database is saved
    @param history: Earlier messages, so a follow-up can be understood
    @param api_key: A key the user typed on the screen
    @param mode: "standard" or "agent"
    @param technique: "none", "hyde" or "step-back"
    @param use_graph: Add relationships from the documents' graphs
    @return: A generator of dictionaries. A failure is one with "error"
    """
    if not (question or "").strip():
        yield {"error": "Type a question first.", "done": True}
        return
    db = open_library(user_id, folder)
    if not rag.list_files(db):
        yield {"error": "Upload a PDF first.", "done": True}
        return
    try:
        llm = llm or get_llm(api_key)
        question = standalone_question(question, history, llm)
        if mode == "agent":
            stream = stream_agent(db, question, llm)
        else:
            facts = graph.facts_for(user_id, question, folder) if use_graph else []
            stream = stream_answer(db, question, llm, technique, facts)
        result = {"answer": "", "sources": []}
        for result in stream:
            yield {"answer": result["answer"], "steps": result.get("steps", [])}
        sources = [] if is_refusal(result["answer"]) else result["sources"]
        yield {"answer": result["answer"], "steps": result.get("steps", []), "done": True,
               "sources": cited(user_id, result["answer"], sources, folder)}
    except ValueError as error:
        yield {"error": str(error), "done": True}
    except Exception as error:
        if type(error).__name__ == "RateLimitError":
            yield {"done": True, "error": "Your key has reached its request limit for this model. Wait and try again, "
                   "or set GROQ_MODEL or OPENAI_MODEL in .env to another model."}
            return
        logging.exception("Could not answer")
        yield {"done": True, "error": "The model could not be reached. Check your key and connection, then try again."}


# (86) Build the relationship graph for one document.
def build_graph(user_id, file, folder=rag.DB_DIR, api_key=None, llm=None):
    """What: extracts relationships from the chosen document, with a message about the outcome.

    Why: building costs one model call per chunk, so the user asks for it.

    @param user_id: The user's id
    @param file: Chosen file name
    @param folder: Folder where the database is saved
    @param api_key: A key typed on the screen
    @param llm: The language model, chosen from the key when not given
    @return: A message
    """
    if not file:
        return "Choose a document first."
    try:
        count, cut = graph.build(user_id, file, llm or get_llm(api_key), folder)
    except ValueError as error:
        return str(error)
    except Exception:
        logging.exception("Could not build the graph")
        return "The graph could not be built. Check your key and connection."
    note = f" Only the first {graph.MAX_CHUNKS} passages were read." if cut else ""
    return f"{file}: {count} relationships found.{note}"


# (87) The same for callers that only want the finished answer.
def ask(user_id, question, llm=None, folder=rag.DB_DIR, history=None):
    """What: runs events to the end.

    Why: tests and the small chat on the "How it works" page want one value.

    @param user_id: A long random id that identifies the user
    @param question: The question the user typed
    @param llm: The language model to use
    @param folder: Folder where the database is saved
    @param history: Earlier messages
    @return: The reply or error text, and the cited pages
    """
    last = {}
    for last in events(user_id, question, llm, folder, history):
        pass
    return last.get("error") or last.get("answer", ""), last.get("sources", [])
