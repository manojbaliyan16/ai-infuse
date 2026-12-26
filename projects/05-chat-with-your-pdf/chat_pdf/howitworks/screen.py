"""The "How it works" tab.

It exists to lay out the explanations and demos, one section for each idea.
"""

# (128) Import the screen library, the demos and the explanations.
import gradio as gr

from chat_pdf.documents import chunking
from chat_pdf.howitworks import demos, text

WORDS = "A cat is sleeping on the couch.\nA kitten naps on the sofa.\nThe stock market fell today.\nShares dropped sharply.\nI love writing code.\nProgramming is fun."


# (129) Build the tab inside the app.
def build_lab(user):
    """What: adds a section per idea, each with an explanation and something to try.

    Why: the app should teach how it works, using its own parts.

    @param user: The browser state holding the user's id
    """
    with gr.Accordion("1. Why this exists, and the pipeline on a real question", open=True):
        gr.Markdown(text.WHY)
        question = gr.Textbox("Can I work from home?", label="Follow one question through every step")
        run = gr.Button("Walk through it", variant="primary")
        steps = gr.Markdown()
        run.click(demos.walk_through, [user, question], steps)
    with gr.Accordion("2. Embeddings", open=False):
        gr.Markdown(text.VECTORS)
        with gr.Row():
            first = gr.Textbox("A cat is sleeping on the couch.", label="Sentence A")
            second = gr.Textbox("A kitten is napping on the sofa.", label="Sentence B")
        meter = gr.Markdown()
        gr.Button("Compare").click(demos.similarity, [first, second], meter)
        lines = gr.Textbox(WORDS, lines=6, label="Map these sentences (one per line)")
        picture = gr.HTML()
        gr.Button("Draw the map").click(demos.sentence_map, lines, picture)
        gr.Markdown("**Word arithmetic.** Also try paris - france + india, or walking - walk + run.")
        with gr.Row():
            a, b, c = gr.Textbox("king", label="Start"), gr.Textbox("man", label="Minus"), gr.Textbox("woman", label="Plus")
        result = gr.Markdown()
        gr.Button("Calculate").click(demos.analogy, [a, b, c], result)
    with gr.Accordion("3. Chunking", open=False):
        gr.Markdown(text.CHUNKS)
        source = gr.Textbox(demos.SAMPLE_TEXT, lines=8, label="Text to cut")
        with gr.Row():
            strategy = gr.Dropdown(chunking.STRATEGIES, value="fixed", label="Strategy")
            size = gr.Slider(60, 1500, value=80, step=10, label="Chunk size")
            overlap = gr.Slider(0, 300, value=0, step=10, label="Overlap")
        chunks = gr.Markdown()
        gr.Button("Cut").click(demos.chunk_view, [source, strategy, size, overlap], chunks)
    with gr.Accordion("4. Vector databases", open=False):
        gr.Markdown(text.STORES)
    with gr.Accordion("5. Hybrid search and reranking", open=False):
        gr.Markdown(text.RANKING + "\nUse the walk-through in section 1 to see the lists before and after, for your own question.")
