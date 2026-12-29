"""Kept copies of the PDFs, and pictures of their pages with the cited lines marked.

It exists so an answer can be shown on the real page, not only quoted.
"""

# ④ Import hashing, image encoding, threading and the PDF renderer.
import base64
import hashlib
import io
import re
import shutil
import threading
from pathlib import Path

import pypdfium2 as pdfium

from chat_pdf.documents import rag

# ⑩ pdfium must not be used by two threads at once, and Gradio answers users in parallel.
LOCK = threading.Lock()


# ㊲ Say where one user's copy of one file lives.
def pdf_path(user_id, file, folder=rag.DB_DIR):
    """What: returns the path of a user's kept PDF. Nothing is created.

    Why: each user needs a separate folder, and a file name must not be able to leave it.

    @param user_id: A long random id that identifies the user
    @param file: Name of the file
    @param folder: Folder where the database is saved
    @return: The path inside that user's own folder
    """
    code = hashlib.sha256(user_id.encode()).hexdigest()[:32]
    return Path(folder) / "pdfs" / code / Path(file).name


# (54) Keep a copy of an uploaded PDF.
def keep_copy(user_id, source, folder=rag.DB_DIR):
    """What: copies the upload into the user's folder, replacing an older copy.

    Why: the upload itself is a temporary file, and the page has to be drawn later.

    @param user_id: A long random id that identifies the user
    @param source: Path of the uploaded PDF
    @param folder: Folder where the database is saved
    """
    target = pdf_path(user_id, source, folder)
    target.parent.mkdir(parents=True, exist_ok=True)
    # A new version of the file makes an old relationship graph wrong.
    target.with_suffix(".graph.json").unlink(missing_ok=True)
    shutil.copyfile(source, target)


# (89) Delete a kept copy.
def delete_copy(user_id, file, folder=rag.DB_DIR):
    """What: deletes the user's copy of a file, if there is one.

    Why: removing a document must really remove it.

    @param user_id: A long random id that identifies the user
    @param file: Name of the file
    @param folder: Folder where the database is saved
    """
    path = pdf_path(user_id, file, folder)
    path.unlink(missing_ok=True)
    path.with_suffix(".graph.json").unlink(missing_ok=True)


# (57) Make text comparable between the two PDF libraries.
def normalise(text):
    """What: joins runs of spaces and line breaks into one space, lower-cases, and records positions.

    Why: pypdf made the stored text and pdfium draws the page, and they space lines differently.

    @param text: Any text
    @return: The simplified text, and for each of its characters the position in the original
    """
    out, positions = [], []
    for i, char in enumerate(text):
        for simple in char.translate(rag.LIGATURES).lower():
            if simple.isspace() or simple == "\x00":
                if not out or out[-1] == " ":
                    continue
                simple = " "
            out.append(simple)
            positions.append(i)
    return "".join(out), positions


# (56) Draw a page and find where the given sentences are on it.
def page_view(path, number, sentences):
    """What: renders one page and returns boxes around the sentences found on it.

    Why: this is what lets the screen highlight the lines behind an answer.

    @param path: Path of the kept PDF
    @param number: Page number, counted from 1
    @param sentences: Sentences to mark
    @return: The page as a base64 PNG, and boxes as (left, top, width, height) in percent of the page
    """
    with LOCK:
        document = pdfium.PdfDocument(str(path))
        try:
            page = document[number - 1]
            width, height = page.get_size()
            picture = io.BytesIO()
            page.render(scale=1.6).to_pil().save(picture, "PNG", optimize=True)

            boxes = []
            # On a rotated page the positions would not match the picture, so nothing is marked.
            if page.get_rotation() == 0:
                text_page = page.get_textpage()
                text, positions = normalise(text_page.get_text_range())
                for sentence in sentences:
                    wanted = normalise(sentence)[0].strip()
                    start = text.find(wanted) if wanted else -1
                    if start < 0:
                        continue
                    first, last = positions[start], positions[start + len(wanted) - 1]
                    for i in range(text_page.count_rects(first, last - first + 1)):
                        left, bottom, right, top = text_page.get_rect(i)
                        boxes.append((100 * left / width, 100 * (height - top) / height,
                                      100 * (right - left) / width, 100 * (top - bottom) / height))
        finally:
            document.close()
    return base64.b64encode(picture.getvalue()).decode(), boxes


# (79) Cut the stored text into whole sentences.
def sentences_of(text):
    """What: joins wrapped lines, keeps headings apart, and splits at sentence ends.

    Why: a PDF breaks lines in the middle of sentences, which would leave only fragments to mark.

    @param text: The text of one passage
    @return: A list of sentences
    """
    blocks, current = [], ""
    for line in text.split("\n"):
        current = f"{current} {line.strip()}".strip()
        # A line that ends a sentence, or a short one such as a heading, closes the block.
        if current.endswith((".", "!", "?", ":")) or len(line.strip()) < 30:
            blocks.append(current)
            current = ""
    blocks.append(current)
    return [part for block in blocks for part in re.split(r"(?<=[.!?])\s+", block) if len(part) > 20]


# (80) Cut the answer into the separate things it states.
def claims_of(reply):
    """What: removes Markdown and file or page citations, then splits into sentences, bullets and bracketed remarks.

    Why: each statement is matched with its own line. Citations would pull the match the wrong way.

    @param reply: The answer the model gave
    @return: A list of statements
    """
    text = re.sub(r"[\[(][^\[\]()]*(?:\.pdf|page\s*\d)[^\[\]()]*[\])]", " ", reply, flags=re.I)
    text = re.sub(r"\S+\.pdf,?(?:\s*page:?\s*\d+)?|\b(?:source|file|page):?\s*\d*", " ", text, flags=re.I)
    text = re.sub(r"[*_`#>]", "", text)
    parts = re.split(r"(?<=[.!?])\s+|\n+|\s[\u2022-]\s|\s\(|\)", text)
    return [part.strip(" -\u2013\u2014\u2022()[]") for part in parts if len(part.strip()) > 12]


# (78) Choose the sentences that the answer rests on.
def best_sentences(reply, sources, minimum=0.55):
    """What: for each statement in the answer, picks the source sentence closest to it.

    Why: only the lines the answer came from should light up, one for each thing it says.

    @param reply: The answer the model gave
    @param sources: List of {"file", "page", "text"} sent to the model
    @param minimum: A statement with no sentence this close marks nothing
    @return: A list of (file, page, sentence), strongest match first
    """
    found = []
    for source in sources:
        for sentence in sentences_of(source["text"]):
            item = (source["file"], source["page"], sentence)
            if item not in found:
                found.append(item)
    claims = claims_of(reply)
    if not found or not claims:
        return []
    vectors = rag.embeddings.embed_documents([sentence for _, _, sentence in found])
    chosen = {}
    for claim in rag.embeddings.embed_documents(claims):
        scores = [sum(a * b for a, b in zip(claim, vector)) for vector in vectors]
        best = max(range(len(found)), key=scores.__getitem__)
        if scores[best] >= minimum:
            chosen[found[best]] = max(scores[best], chosen.get(found[best], 0))
    return sorted(chosen, key=chosen.get, reverse=True)
