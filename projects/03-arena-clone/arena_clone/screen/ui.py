"""The page layout and the wiring between the controls. All text shown after a click comes from view.py."""
import random

import gradio as gr

from arena_clone.config import db_path
from arena_clone.battle.groq_client import ask as groq_ask
from arena_clone.battle.groq_client import list_models as groq_list_models
from arena_clone.screen.handlers import make_handlers
from arena_clone.screen.view import render_empty_html

HEADER_HTML = (
    '<header class="ptw-banner"><div>'
    '<h1 class="ptw-brand">AI Arena Clone</h1>'
    '<p class="ptw-tagline">Two real models answer. You vote. Then you see who wrote what.</p>'
    '</div><span class="ptw-badge">One fixed pair, your votes only</span></header>'
)

FOOTER_HTML = (
    '<footer class="ptw-footer">'
    "<p>Your prompt goes to Groq, once for each model. Your key is used for the request and is not saved.</p>"
    "<p>A model may name itself in its answer. When that happens the blind is weaker, and the page warns you.</p>"
    "</footer>"
)

VOTES = [("a", "A is better"), ("b", "B is better"), ("tie", "Tie"), ("both_bad", "Both bad")]


def build_app(ask=groq_ask, list_models=groq_list_models, db=None, rng=None, env=None) -> gr.Blocks:
    battle, vote = make_handlers(db or db_path(), ask, list_models, rng or random.Random(), env)

    with gr.Blocks(title="AI Arena Clone", analytics_enabled=False) as demo:
        gr.HTML(HEADER_HTML, padding=False)
        prompt = gr.Textbox(
            label="Your prompt",
            lines=3,
            max_lines=8,
            placeholder="Ask anything. Both models get exactly the same question.",
            elem_id="prompt",
        )
        with gr.Accordion("Use a different Groq key", open=False, elem_id="key-box"):
            api_key = gr.Textbox(label="Groq API key (optional)", type="password", placeholder="Leave empty to use GROQ_API_KEY from .env", elem_id="api-key")
        battle_button = gr.Button("Start battle", variant="primary", elem_id="battle")
        status = gr.HTML("", elem_id="status", padding=False)
        answers = gr.HTML(render_empty_html(), elem_id="answers", padding=False)
        battle_id = gr.State("")
        with gr.Row(visible=False, elem_id="votes") as votes:
            vote_buttons = {choice: gr.Button(label, elem_id=f"vote-{choice}", elem_classes=["arena-vote"]) for choice, label in VOTES}
        reveal = gr.HTML("", elem_id="reveal", padding=False)
        gr.HTML(FOOTER_HTML, padding=False)

        battle_button.click(battle, [prompt, api_key], [status, answers, votes, battle_id, reveal], api_name="battle", show_progress="hidden")
        for choice, button in vote_buttons.items():
            button.click(lambda bid, c=choice: vote(c, bid), battle_id, [status, votes, reveal], api_name=f"vote_{choice}", show_progress="hidden")
    return demo
