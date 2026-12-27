import re

from arena_clone.screen.tokens import TEXT_PAIRS, TOKENS, UI_PAIRS, contrast_ratio


def test_contrast_ratio_matches_the_wcag_reference_values():
    assert round(contrast_ratio("#000000", "#ffffff"), 1) == 21.0
    assert contrast_ratio("#777777", "#777777") == 1.0


def test_every_token_is_a_hex_colour():
    for name, value in TOKENS.items():
        assert re.fullmatch(r"#[0-9a-f]{6}", value), name


def test_every_text_pair_reaches_4_5_to_1():
    for foreground, background in TEXT_PAIRS:
        ratio = contrast_ratio(TOKENS[foreground], TOKENS[background])
        assert ratio >= 4.5, f"{foreground} on {background} is only {ratio:.2f}"


def test_every_control_and_focus_pair_reaches_3_to_1():
    for foreground, background in UI_PAIRS:
        ratio = contrast_ratio(TOKENS[foreground], TOKENS[background])
        assert ratio >= 3.0, f"{foreground} on {background} is only {ratio:.2f}"


def test_the_soft_border_is_decorative_only():
    # It is deliberately too faint to mark the edge of a control, so it must not be listed as one.
    assert contrast_ratio(TOKENS["border_soft"], TOKENS["surface"]) < 3.0
    assert all(foreground != "border_soft" for foreground, _ in UI_PAIRS)
