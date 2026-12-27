from types import SimpleNamespace

from arena_clone.config import LABELS, PAIR
from arena_clone.models import Standing
from arena_clone.battle.scoring import standings
from arena_clone.screen.view import (
    render_answers_html,
    render_empty_html,
    render_error_html,
    render_notice_html,
    render_progress_html,
    render_reveal_html,
    render_scoreboard_html,
)

A, B = PAIR


def started(leak=False, truncated=False, left=None):
    return SimpleNamespace(leak_notice=leak, truncated=truncated, battles_left=left)


def reveal(choice="a", label_a="Model One", label_b="Model Two"):
    return SimpleNamespace(choice=choice, label_a=label_a, label_b=label_b)


def test_answer_text_is_escaped_so_a_model_cannot_inject_html():
    html = render_answers_html("<script>alert(1)</script>", "<b>bold</b> & more")
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "<b>" not in html and "&lt;b&gt;bold&lt;/b&gt; &amp; more" in html


def test_two_answers_are_shown_side_by_side_with_their_letters_and_line_breaks():
    html = render_answers_html("first\nsecond", "other")
    assert html.count('class="arena-card arena-answer"') == 2
    assert "Answer A" in html and "Answer B" in html and "first<br>second" in html


def test_the_notice_lists_only_what_applies():
    assert render_notice_html(started()) == ""
    assert "may name the model" in render_notice_html(started(leak=True))
    assert "cut at the length cap of 700" in render_notice_html(started(truncated=True))
    assert "Battles left today at your Groq limit: 66." in render_notice_html(started(left=66))


def test_the_reveal_names_both_models_and_repeats_the_choice():
    html = render_reveal_html(reveal("tie", "Model <One>", "Model Two"))
    assert "You chose: Tie." in html
    assert "Answer A was <strong>Model &lt;One&gt;</strong>" in html and "Answer B was <strong>Model Two</strong>" in html


def test_the_scoreboard_shows_rates_with_their_intervals():
    votes = [{"model_a": A, "model_b": B, "choice": "a"}] * 3 + [{"model_a": A, "model_b": B, "choice": "b"}]
    html = render_scoreboard_html(standings(votes, PAIR), "Too few votes to call a winner", LABELS)
    # Wilson 95 percent, worked by hand: 3 of 4 is 30% to 95%, 1 of 4 is 5% to 70%
    assert "75% (30% to 95%)" in html and "25% (5% to 70%)" in html
    assert LABELS[A] in html and LABELS[B] in html
    assert "Too few votes to call a winner" in html and "your votes only" in html


def test_the_scoreboard_says_so_when_there_are_no_decisive_votes():
    empty = {m: Standing(m, 0, 0, 0, 0, 0, None, None, None) for m in PAIR}
    assert "no decisive votes yet" in render_scoreboard_html(empty, "v", LABELS)


def test_errors_are_alerts_start_with_a_capital_end_with_a_stop_and_are_escaped():
    html = render_error_html("the <b>model</b> failed")
    assert 'role="alert"' in html and "The &lt;b&gt;model&lt;/b&gt; failed." in html and "<b>" not in html


def test_progress_is_announced_politely_and_the_empty_state_explains_the_steps():
    assert 'aria-live="polite"' in render_progress_html()
    empty = render_empty_html()
    assert empty.count("<li>") == 3 and "not told which model" in empty


def test_the_score_table_sits_in_its_own_scroll_box_so_it_cannot_widen_the_page():
    votes = [{"model_a": A, "model_b": B, "choice": "a"}]
    html = render_scoreboard_html(standings(votes, PAIR), "v", LABELS)
    assert '<div class="arena-table-wrap"><table class="arena-table">' in html and "</table></div>" in html
