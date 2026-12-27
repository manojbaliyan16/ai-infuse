import json
import re

from arena_clone.screen.arena_css import ARENA_CSS
from arena_clone.config import LABELS, PAIR
from arena_clone.screen.ui import FOOTER_HTML, HEADER_HTML, build_app
from arena_clone.screen.view import render_empty_html


def parts(demo):
    config = demo.get_config_file()
    return {c["props"]["elem_id"]: c for c in config["components"] if c["props"].get("elem_id")}


def test_the_prompt_box_and_the_optional_key_box_are_labelled_and_the_key_is_masked():
    found = parts(build_app())
    assert found["prompt"]["props"]["label"] == "Your prompt"
    assert found["api-key"]["props"]["type"] == "password" and "optional" in found["api-key"]["props"]["label"]


def test_start_battle_is_the_primary_button():
    assert parts(build_app())["battle"]["props"]["variant"] == "primary"


def test_there_are_four_vote_buttons_and_they_start_hidden():
    found = parts(build_app())
    labels = [found[f"vote-{c}"]["props"]["value"] for c in ("a", "b", "tie", "both_bad")]
    assert labels == ["A is better", "B is better", "Tie", "Both bad"]
    assert found["votes"]["props"]["visible"] is False


def test_the_page_starts_with_the_how_it_works_card_and_an_empty_reveal():
    found = parts(build_app())
    assert found["answers"]["props"]["value"] == render_empty_html() and found["reveal"]["props"]["value"] == ""


def test_the_page_config_never_contains_a_model_name():
    text = json.dumps(build_app().get_config_file(), default=str).lower()
    for model in PAIR:
        assert model.lower() not in text and LABELS[model].lower() not in text
    assert "gpt-oss" not in text and "qwen" not in text and "alibaba" not in text


def test_the_brand_is_the_one_top_level_heading_and_analytics_are_off():
    assert HEADER_HTML.count("<h1") == 1 and "AI Arena Clone" in HEADER_HTML.split("</h1>")[0]
    assert build_app().get_config_file().get("analytics_enabled") is False


def test_the_footer_states_the_privacy_and_blind_limits():
    assert "not saved" in FOOTER_HTML and "name itself" in FOOTER_HTML


def test_the_arena_css_uses_colours_only_through_the_token_variables():
    assert not re.findall(r"#[0-9a-fA-F]{3,6}\b", ARENA_CSS)
    assert "var(--ptw-" in ARENA_CSS


def test_the_answers_stack_on_a_phone():
    assert "@media (max-width: 760px)" in ARENA_CSS and ".arena-grid { grid-template-columns: minmax(0, 1fr); }" in ARENA_CSS


def test_the_score_table_scrolls_inside_its_box_and_has_no_heavy_borders():
    assert ".arena-table-wrap { overflow-x: auto; }" in ARENA_CSS
    assert ".arena-card { " in ARENA_CSS and "min-width: 0" in ARENA_CSS
    assert ".arena-table tr { border: none !important; }" in ARENA_CSS  # the dark lines are drawn on the rows
    assert "border-left: none !important" in ARENA_CSS  # Gradio draws dark table borders by default, and its rule is stronger than a plain one


def test_the_result_areas_do_not_take_their_width_from_their_content():
    """On a phone the wide score table made Gradio's outer boxes wider than the screen. contain: inline-size stops that."""
    for selector in ("#answers", "#reveal", "#status"):
        assert f"{selector} {{ contain: inline-size; }}" in ARENA_CSS or f"{selector}, " in ARENA_CSS
    assert "contain: inline-size" in ARENA_CSS


def test_the_browser_tab_title_is_the_app_name():
    assert build_app().title == "AI Arena Clone"
