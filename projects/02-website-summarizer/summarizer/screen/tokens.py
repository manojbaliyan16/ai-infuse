"""Design tokens for the Studio style. One place for every colour, so the CSS and the theme cannot drift apart."""

TOKENS = {
    "page": "#faf6ef",
    "surface": "#fffdf9",
    "text": "#2a2520",
    "muted": "#6b6050",
    "accent": "#c2410c",
    "accent_hover": "#9a3412",
    "on_accent": "#ffffff",
    "banner_start": "#b83a0a",  # the header gradient: white text on both ends must stay at 4.5:1
    "banner_end": "#d4440b",
    "border_control": "#8a7e6c",  # inputs and buttons: must reach 3:1 against the surface
    "border_soft": "#eadfcc",  # decorative dividers only, never the edge of a control
    "verified_text": "#35502a",
    "verified_bg": "#e8f0e2",
    "warning_text": "#7a3f06",
    "warning_bg": "#fbebd3",
    "error_text": "#8a1c14",
    "error_bg": "#fdecea",
}

# Text pairs (foreground, background) that must reach 4.5:1 (WCAG AA for normal text).
TEXT_PAIRS = [
    ("text", "page"),
    ("text", "surface"),
    ("muted", "page"),
    ("muted", "surface"),
    ("on_accent", "accent"),
    ("on_accent", "accent_hover"),
    ("on_accent", "banner_start"),
    ("on_accent", "banner_end"),
    ("accent", "page"),
    ("accent", "surface"),
    ("verified_text", "verified_bg"),
    ("warning_text", "warning_bg"),
    ("error_text", "error_bg"),
]

# Non-text pairs that must reach 3:1 (WCAG 1.4.11): control borders and the keyboard focus ring.
UI_PAIRS = [
    ("border_control", "surface"),
    ("border_control", "page"),
    ("accent", "page"),
    ("accent", "surface"),
]


def _linear(channel: int) -> float:
    value = channel / 255
    return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4


def luminance(color: str) -> float:
    r, g, b = (int(color.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _linear(r) + 0.7152 * _linear(g) + 0.0722 * _linear(b)


def contrast_ratio(foreground: str, background: str) -> float:
    lighter, darker = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)
