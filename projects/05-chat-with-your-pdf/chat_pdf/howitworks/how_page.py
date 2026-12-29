"""The "How it works" page, built with Gradio, including the small class-style chat.

It exists so the demos and the gr.ChatInterface from class stay available beside the main screen.
"""

# (106) Import the screen library, the actions and the demos.
import gradio as gr

from chat_pdf import handlers
from chat_pdf.howitworks.screen import build_lab


# (107) Build the page.
def build_how_page():
    """What: the demos, plus a plain gr.ChatInterface over your documents.

    Why: the class built its app with gr.ChatInterface, so that version is kept to compare.

    @return: The Gradio Blocks page
    """
    with gr.Blocks(title="How it works") as page:
        gr.Markdown("# How it works\n[Back to the app](/)")
        user = gr.State("")
        # The same cookie as the main screen says whose documents to use.
        page.load(_who, None, user)
        build_lab(user)
        with gr.Accordion("6. The class version: a plain Gradio chat", open=False):
            gr.ChatInterface(lambda message, history, uid: handlers.ask(uid, message)[0] if uid else "Upload a PDF on the main screen first.",
                             additional_inputs=[user])
    return page


# (108) Read the user's id from the cookie.
def _who(request: gr.Request):
    """What: returns the id the main screen put in a cookie.

    Why: the demos should use the same documents as the main screen.

    @param request: The browser's request
    @return: The id, or empty for a first-time visitor
    """
    return request.cookies.get("uid", "")
