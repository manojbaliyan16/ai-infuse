"""The functions the buttons call. They turn every outcome into HTML and never show the text of an unexpected error."""
import logging
import os

import gradio as gr

from arena_clone.battle import arena
from arena_clone.config import LABELS
from arena_clone.models import AppError
from arena_clone.screen.view import (
    render_answers_html,
    render_error_html,
    render_notice_html,
    render_progress_html,
    render_reveal_html,
    render_scoreboard_html,
)

log = logging.getLogger("ai_arena_clone")


def make_handlers(db, ask, list_models, rng, env=None):
    """Returns (battle, vote). The model calls, the random choice and the environment are passed in, so tests control all three."""
    env = os.environ if env is None else env

    def battle(prompt, key_box):
        """Generator: yields (status, answers, votes_row, battle_id, reveal)."""
        hidden = gr.update(visible=False)
        yield render_progress_html(), "", hidden, "", ""
        key = (key_box or "").strip() or (env.get("GROQ_API_KEY") or "").strip()
        try:
            started = arena.start_battle(prompt, key, db, ask=ask, list_models=list_models, rng=rng)
        except AppError as e:
            yield render_error_html(str(e)), "", hidden, "", ""
            return
        except Exception as e:  # the text of an unexpected error could contain the key, so only its type is logged
            log.error("unexpected %s in battle", type(e).__name__)
            yield render_error_html("Something went wrong. Please try again."), "", hidden, "", ""
            return
        yield (
            render_notice_html(started),
            render_answers_html(started.answer_a, started.answer_b),
            gr.update(visible=True),
            started.battle_id,
            "",
        )

    def vote(choice, battle_id):
        """Returns (status, votes_row, reveal). The battle id is the only thing the browser sends besides the choice."""
        hidden = gr.update(visible=False)
        if not battle_id:
            return render_error_html("Start a battle first."), hidden, ""
        try:
            reveal = arena.cast_vote(battle_id, choice, db)
        except AppError as e:
            return render_error_html(str(e)), hidden, ""
        except Exception as e:
            log.error("unexpected %s in vote", type(e).__name__)
            return render_error_html("Something went wrong. Please try again."), hidden, ""
        return "", hidden, render_reveal_html(reveal) + render_scoreboard_html(reveal.standings, reveal.verdict, LABELS)

    return battle, vote
