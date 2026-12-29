"""Receipts: ask your PDF, get receipts. Start it with: ../../.venv/bin/python app.py

It exists to serve the screen in web/ and answer its requests. The work is done in handlers.py.
"""

# ① Import the server, the screen library and the actions.
import json
import os
import secrets
import tempfile
from pathlib import Path

import gradio as gr
from fastapi import File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from chat_pdf import handlers
from chat_pdf.documents import housekeeping
from chat_pdf.documents import pages
from chat_pdf.answering import providers
from chat_pdf.documents import rag
from chat_pdf import tracing
from chat_pdf.howitworks.how_page import build_how_page
from chat_pdf.howitworks.theme import CSS, THEME

HERE = Path(__file__).parent
WEB = HERE / "web"


# (58) What the screen sends with a question.
class Question(BaseModel):
    """What: the fields of one question. Why: the server checks their types before anything runs."""

    question: str
    history: list[dict] = []
    agent: bool = False
    technique: str = "none"
    graph: bool = False
    key: str = ""


# (91) What the screen sends to build a graph.
class GraphRequest(BaseModel):
    """What: which document to map. Why: checked like a question."""

    file: str
    key: str = ""


# ㉝ Find or create the visitor's id.
def user_of(request: Request, response: Response | None = None):
    """What: reads the id from the browser's cookie, giving a long random one to a new visitor.

    Why: the id keeps users apart and works like a password. Scripts cannot read the cookie.

    @param request: The browser's request
    @param response: Where a new cookie is set. Without it, a visitor with no cookie is refused
    @return: The id
    """
    user_id = request.cookies.get("uid", "")
    if len(user_id) >= 32:
        return user_id
    if response is None:
        raise HTTPException(401, "Reload the page to start a session.")
    user_id = secrets.token_urlsafe(32)
    response.set_cookie("uid", user_id, max_age=365 * 86400, httponly=True, samesite="lax")
    return user_id


# ㉟ List a user's documents with their page counts.
def documents(user_id):
    """What: returns {"name", "pages"} for each stored file.

    Why: the screen shows each document with its length and lets you page through it.

    @param user_id: The user's id
    @return: A list of dictionaries
    """
    result = []
    for name in rag.list_files(handlers.open_library(user_id)):
        path = pages.pdf_path(user_id, name)
        count = 0
        if path.exists():
            with pages.LOCK:
                pdf = pages.pdfium.PdfDocument(str(path))
                count = len(pdf)
                pdf.close()
        result.append({"name": name, "pages": count})
    return result


# ㉚ Build the server and its routes.
def build_app():
    """What: serves the screen, its data and the "How it works" page.

    Why: a function so tests can build it without starting a server.

    @return: The server
    """
    server = gr.Server()
    server.mount("/static", StaticFiles(directory=WEB), name="static")

    # ㉛ Send the screen.
    @server.get("/")
    def home():
        """What: sends the screen. Why: this replaces Gradio's own page.

        @return: index.html
        """
        return FileResponse(WEB / "index.html")

    # ㉜ Start the visitor's session.
    @server.get("/api/session")
    def session(request: Request, response: Response):
        """What: starts the visitor's session. Why: the screen needs to know if a key box is wanted.

        @param request: The request
        @param response: The reply, for the cookie
        @return: Whether the app is shared, and the limits
        """
        user_of(request, response)
        return {"shared": providers.is_shared(), "maxFiles": handlers.MAX_FILES, "maxMb": handlers.MAX_MB}

    # ㉞ List the visitor's documents.
    @server.get("/api/documents")
    def list_documents(request: Request):
        """What: lists the documents. Why: for the shelf.

        @param request: The request
        @return: The documents
        """
        return documents(user_of(request))

    # ㊸ Take the uploaded PDFs.
    @server.post("/api/documents")
    def upload(request: Request, files: list[UploadFile] = File(...)):
        """What: saves each upload to a temporary folder and adds it. Why: limits are checked while reading.

        @param request: The request
        @param files: The uploaded files
        @return: One message per file
        """
        user_id, messages = user_of(request), []
        for upload_file in files:
            name = Path(upload_file.filename or "file.pdf").name
            data = upload_file.file.read(handlers.MAX_MB * 1024 * 1024 + 1)
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / name
                path.write_bytes(data)
                messages.append(handlers.upload(user_id, [path])[0])
        return {"messages": messages}

    # (86) Remove a document.
    @server.delete("/api/documents/{name}")
    def delete(name: str, request: Request):
        """What: removes one document. Why: the user's choice.

        @param name: File name
        @param request: The request
        @return: The report
        """
        user_id = user_of(request)
        if name not in rag.list_files(handlers.open_library(user_id)):
            raise HTTPException(404, "No such document.")
        return {"message": handlers.remove(user_id, name)[0]}

    # (55) Send the picture of one page.
    @server.get("/api/page")
    def page(file: str, number: int, request: Request):
        """What: sends the picture of one page. Why: the viewer. Only your own files are served.

        @param file: File name
        @param number: Page number from 1
        @param request: The request
        @return: A PNG
        """
        user_id = user_of(request)
        path = pages.pdf_path(user_id, file)
        if not path.exists() or number < 1:
            raise HTTPException(404, "No such page.")
        try:
            picture = pages.page_view(path, number, [])[0]
        except Exception:
            raise HTTPException(404, "No such page.")
        return Response(pages.base64.b64decode(picture), media_type="image/png",
                        headers={"Cache-Control": "private, no-store"})

    # (59) Take a question and stream the answer.
    @server.post("/api/ask")
    def ask(body: Question, request: Request):
        """What: streams the answer, one JSON object per line. Why: the reply appears as it is written.

        @param body: The question and settings
        @param request: The request
        @return: The stream
        """
        stream = handlers.events(user_of(request), body.question, history=body.history, api_key=body.key.strip(),
                                 mode="agent" if body.agent else "standard", technique=body.technique,
                                 use_graph=body.graph)
        return StreamingResponse((json.dumps(event) + "\n" for event in stream), media_type="application/x-ndjson")

    # (92) Build a document's relationship graph.
    @server.post("/api/graph")
    def build_graph(body: GraphRequest, request: Request):
        """What: maps the relationships of one document. Why: on request, as it costs model calls.

        @param body: The file and key
        @param request: The request
        @return: The report
        """
        return {"message": handlers.build_graph(user_of(request), body.file, api_key=body.key.strip())}

    return gr.mount_gradio_app(server, build_how_page(), path="/how", theme=THEME, css=CSS)


# ㉖ Start the program: optional tracing, delete old users' data, then serve.
if __name__ == "__main__":
    if os.getenv("TRACE") == "1":
        tracing.start()
    housekeeping.expire()
    build_app().launch(share=os.getenv("SHARE") == "1", max_file_size=f"{handlers.MAX_MB}mb")
