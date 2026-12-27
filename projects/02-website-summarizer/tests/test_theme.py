import re

from summarizer.screen.theme import CSS, HEAD, JS, build_theme
from summarizer.screen.tokens import TOKENS


def test_css_defines_every_token_as_a_variable():
    for name, value in TOKENS.items():
        assert f"--ptw-{name.replace('_', '-')}: {value};" in CSS


def test_css_uses_colours_only_through_the_token_variables():
    body = CSS.split("}", 1)[1]  # everything after the :root block that defines the tokens
    assert not re.findall(r"#[0-9a-fA-F]{3,6}\b", body)


def test_keyboard_focus_is_clearly_visible():
    assert ":focus-visible" in CSS and "outline: 3px solid var(--ptw-accent)" in CSS


def test_there_is_a_phone_layout_and_a_reduced_motion_rule():
    assert "@media (max-width: 760px)" in CSS and "grid-template-columns: minmax(0, 1fr)" in CSS
    assert "@media (prefers-reduced-motion: reduce)" in CSS


def test_the_result_shows_the_answer_then_the_evidence_and_the_split_stacks_on_phones():
    assert ".ptw-grid { display: grid; grid-template-columns: minmax(0, 1fr);" in CSS
    assert "@media (max-width: 760px)" in CSS and "#ptw-right { border-left: none; border-top:" in CSS


def test_the_theme_stays_light_on_a_dark_system():
    theme = build_theme()
    assert theme.body_background_fill == TOKENS["page"]
    assert theme.body_background_fill_dark == TOKENS["page"]
    assert theme.body_text_color_dark == TOKENS["text"]
    assert theme.button_primary_background_fill_dark == TOKENS["accent"]


def test_the_accent_is_the_primary_colour_so_no_default_blue_is_left():
    theme = build_theme()
    assert theme.primary_500 == TOKENS["accent"]


def test_fonts_are_loaded_with_a_system_fallback_in_the_css():
    assert "fonts.googleapis.com" in HEAD and "Source+Serif+4" in HEAD
    assert "Georgia" in CSS


def test_placeholder_text_uses_the_readable_muted_colour():
    assert re.search(r"::placeholder \{[^}]*color: var\(--ptw-muted\);[^}]*opacity: 1;", CSS)


def test_small_controls_get_a_bigger_target():
    assert re.search(r'\[role="tab"\] \{[^}]*min-height: 44px', CSS)
    assert re.search(r"#copy-box button \{[^}]*min-height: 44px", CSS)
    assert re.search(r"\.ptw-main sup a \{[^}]*padding: 6px 10px", CSS)


def test_text_boxes_show_a_focus_ring_when_they_have_focus():
    assert re.search(r"#api-key:focus-within[^{]*\{[^}]*outline: 3px solid var\(--ptw-accent\)", CSS)


def test_the_radio_groups_are_given_a_name_for_screen_readers():
    assert "MutationObserver" in JS
    assert "'#roles', 'Your role'" in JS and "'#style', 'Summary style'" in JS
    assert "'#tone', 'Personality'" in JS
