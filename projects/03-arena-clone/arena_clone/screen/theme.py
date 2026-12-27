"""The Studio style: cream paper, serif headings, one terracotta accent. Colours come only from tokens.py."""
import gradio as gr

from arena_clone.screen.tokens import TOKENS as T

HEAD = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Source+Serif+4:wght@600;700&display=swap">'
)


ACCENT_HUE = gr.themes.Color(
    c50="#fff4ec", c100="#ffe6d5", c200="#fecba8", c300="#fda775", c400="#f27b3d",
    c500=T["accent"], c600=T["accent"], c700=T["accent_hover"], c800="#7c2d12", c900="#5f2410", c950="#431407",
    name="accent",
)


# Gradio draws the role and style options as a fieldset with no legend, so a screen reader hears a group with no name.
# This gives each group an aria-label, and keeps doing it because Gradio redraws the page as it updates.
JS = """() => {
  const name = (selector, text) => { const el = document.querySelector(selector); if (el && !el.getAttribute('aria-label')) el.setAttribute('aria-label', text); };
  const apply = () => { name('#roles', 'Your role'); name('#style', 'Summary style'); name('#tone', 'Personality'); };
  new MutationObserver(apply).observe(document.body, {childList: true, subtree: true});
  apply();
}"""


def build_theme() -> gr.themes.Base:
    """Studio is a light style. The dark variants are set to the same colours so the page stays light on a dark system."""
    colours = {
        "body_background_fill": T["page"],
        "background_fill_primary": T["surface"],
        "background_fill_secondary": T["page"],
        "body_text_color": T["text"],
        "body_text_color_subdued": T["muted"],
        "block_background_fill": T["surface"],
        "block_border_color": T["border_soft"],
        "block_label_text_color": T["muted"],
        "block_title_text_color": T["text"],
        "input_background_fill": T["surface"],
        "input_border_color": T["border_control"],
        "input_border_color_focus": T["accent"],
        "button_primary_background_fill": T["accent"],
        "button_primary_background_fill_hover": T["accent_hover"],
        "button_primary_text_color": T["on_accent"],
        "button_primary_border_color": T["accent"],
        "button_secondary_background_fill": T["surface"],
        "button_secondary_text_color": T["text"],
        "button_secondary_border_color": T["border_control"],
        "link_text_color": T["accent"],
    }
    settings = {**colours, **{f"{name}_dark": value for name, value in colours.items()}}
    return gr.themes.Base(primary_hue=ACCENT_HUE, neutral_hue=gr.themes.colors.stone, font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"]).set(**settings)


_VARIABLES = ":root {" + "".join(f"--ptw-{name.replace('_', '-')}: {value};" for name, value in T.items()) + "}"

CSS = _VARIABLES + """
:root { --ptw-serif: "Source Serif 4", Georgia, "Times New Roman", serif; }
/* Gradio pads every html block; the cards supply their own padding */
.html-container { padding: 0 !important; }
.gradio-container { max-width: 1120px !important; margin: 0 auto !important; font-size: 16px; line-height: 1.6; }
footer { display: none !important; }

/* banner */
.ptw-banner { display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; padding: 22px 28px; border-radius: 16px 16px 0 0; background: linear-gradient(100deg, var(--ptw-banner-start), var(--ptw-banner-end)); color: var(--ptw-on-accent); }
.ptw-brand { font-family: var(--ptw-serif); font-weight: 700; font-size: 32px; letter-spacing: -0.01em; color: var(--ptw-on-accent); }
.ptw-tagline { margin: 4px 0 0; color: var(--ptw-on-accent); font-size: 16px; }
.ptw-badge { font-size: 13px; font-weight: 600; padding: 6px 14px; border-radius: 999px; background: rgba(0, 0, 0, 0.22); color: var(--ptw-on-accent); white-space: nowrap; }

/* the split card: inputs on the left, the result on the right */
#ptw-split { gap: 0 !important; background: var(--ptw-surface); border: 1px solid var(--ptw-border-soft); border-top: none; border-radius: 0 0 16px 16px; box-shadow: 0 12px 32px rgba(120, 53, 15, 0.10); overflow: hidden; }
#ptw-left { padding: 22px 24px; gap: 14px !important; }
#ptw-right { padding: 22px 24px; gap: 14px !important; background: var(--ptw-page); border-left: 1px solid var(--ptw-border-soft); min-width: 0; }
.ptw-label { margin: 0; font-size: 14px; font-weight: 600; color: var(--ptw-text); }
.ptw-sample-row { gap: 10px !important; flex-wrap: wrap; }
.ptw-sample { min-height: 44px; border-radius: 999px !important; border: 1px solid var(--ptw-border-control) !important; background: var(--ptw-surface) !important; color: var(--ptw-text) !important; font-weight: 600; box-shadow: 0 2px 0 var(--ptw-border-soft); }
.ptw-sample:hover { border-color: var(--ptw-accent) !important; color: var(--ptw-accent) !important; }

/* cards */
/* Gradio paints its own grey behind groups of fields; keep the cream style instead */
.form { background: transparent !important; border: none !important; box-shadow: none !important; gap: 12px !important; }

/* every text control gets a visible edge (3:1), not the faint card edge */
#provider, #api-key, #model, #source, #markdown { border: 1px solid var(--ptw-border-control) !important; border-radius: 10px !important; background: var(--ptw-surface); }

/* role tiles */
#roles, #style, #tone { border: none !important; padding: 0; background: transparent !important; }
#roles .wrap { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
#roles label, #style label, #tone label { position: relative; display: flex; align-items: center; justify-content: center; min-height: 48px; padding: 10px 14px; border: 1px solid var(--ptw-border-control); border-radius: 10px; background: var(--ptw-surface); color: var(--ptw-text); font-weight: 500; cursor: pointer; transition: background 120ms ease, color 120ms ease; }
#roles label:hover, #style label:hover, #tone label:hover { border-color: var(--ptw-accent); }
#roles label.selected, #style label.selected, #tone label.selected { background: var(--ptw-accent); border-color: var(--ptw-accent); color: var(--ptw-on-accent); }
#roles input[type="radio"], #style input[type="radio"], #tone input[type="radio"] { position: absolute; opacity: 0; inset: 0; width: 100%; height: 100%; cursor: pointer; }
#style .wrap, #tone .wrap { display: flex; flex-wrap: wrap; gap: 8px; }
#style label, #tone label { min-height: 44px; border-radius: 999px; padding: 6px 12px; font-size: 15px; box-shadow: 0 2px 0 var(--ptw-border-soft); }

/* Gradio's default placeholder colour is too pale to read (about 2.4:1) */
::placeholder { color: var(--ptw-muted); opacity: 1; }

/* controls that are small by default get a bigger target */
[role="tab"] { min-height: 44px; }
#copy-box button { min-height: 44px; }
.ptw-brand { margin: 0; }

/* text boxes show the same focus ring as the other controls */
#provider:focus-within, #api-key:focus-within, #model:focus-within, #source:focus-within, #markdown:focus-within { outline: 3px solid var(--ptw-accent); outline-offset: 2px; }

/* focus */
:focus-visible, #roles label:focus-within, #style label:focus-within, #tone label:focus-within { outline: 3px solid var(--ptw-accent); outline-offset: 2px; }

/* primary button */
#ptw-right { justify-content: flex-start; }
#download { flex: 0 0 auto; height: 44px; min-height: 44px; border: 1px solid var(--ptw-border-control); border-radius: 10px; }
#download[disabled] { opacity: 0.6; }
#generate { min-height: 54px; border-radius: 12px; font-size: 17px; font-weight: 700; background: linear-gradient(100deg, var(--ptw-banner-start), var(--ptw-banner-end)) !important; box-shadow: 0 3px 0 var(--ptw-accent-hover); transition: transform 120ms ease, box-shadow 120ms ease; }
#generate:hover { transform: translateY(-1px); }
#generate:active { transform: translateY(2px); box-shadow: 0 1px 0 var(--ptw-accent-hover); }

/* notes */
.ptw-note, .ptw-role-hint, .ptw-meta, .ptw-footer p { color: var(--ptw-muted); font-size: 14px; margin: 6px 0; }
.ptw-role-hint strong { color: var(--ptw-text); }
.ptw-footer { margin-top: 24px; padding-top: 12px; border-top: 1px solid var(--ptw-border-soft); }
a { color: var(--ptw-accent); }

/* empty, progress, error */
.ptw-empty, .ptw-progress, .ptw-error, .ptw-result { background: var(--ptw-surface); border: 1px solid var(--ptw-border-soft); border-radius: 14px; padding: 24px; }
.ptw-empty h2, .ptw-progress h2, .ptw-error h2, .ptw-result h2 { font-family: var(--ptw-serif); font-size: 22px; margin: 0 0 8px; }
.ptw-empty ol { margin: 0; padding-left: 20px; }
.ptw-progress ol { list-style: none; margin: 0; padding: 0; }
.ptw-step { padding: 6px 0; }
.ptw-step-state { display: inline-block; min-width: 72px; font-size: 12px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: var(--ptw-muted); }
.ptw-step-working { font-weight: 600; }
.ptw-step-working .ptw-step-state { color: var(--ptw-accent); }
.ptw-error { background: var(--ptw-error-bg); color: var(--ptw-error-text); border-color: var(--ptw-error-text); border-left-width: 4px; }
.ptw-error h2, .ptw-error p { color: var(--ptw-error-text); }
.ptw-hint { font-weight: 500; }

/* result: the answer first, the evidence under it */
.ptw-grid { display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px; margin-top: 16px; }
.ptw-main h3 { font-family: var(--ptw-serif); font-size: 18px; margin: 18px 0 6px; }
.ptw-main h3:first-child { margin-top: 0; }
.ptw-main ul { margin: 0; padding-left: 20px; }
.ptw-main li { margin: 6px 0; }
/* Gradio gives superscripts line-height 0; the padding and negative margin make a 24px target without moving the text */
.ptw-main sup a { font-weight: 600; text-decoration: none; display: inline-block; line-height: 1.6; padding: 6px 10px; margin: -6px -10px; }
.ptw-score { font-weight: 600; margin: 8px 0 0; }
.ptw-evidence { background: var(--ptw-page); border: 1px solid var(--ptw-border-soft); border-radius: 10px; padding: 16px; font-size: 14px; align-self: start; }
.ptw-evidence h3 { font-size: 12px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ptw-muted); margin: 0 0 8px; }
.ptw-evidence ol { margin: 0; padding-left: 20px; }
.ptw-evidence li { margin: 0 0 12px; }
.ptw-evidence li:target { outline: 2px solid var(--ptw-accent); outline-offset: 4px; }
.ptw-evidence q { quotes: "\\201C" "\\201D"; }
.ptw-chip { display: inline-block; padding: 1px 8px; border-radius: 999px; font-size: 12px; font-weight: 600; white-space: nowrap; }
.ptw-chip-ok { background: var(--ptw-verified-bg); color: var(--ptw-verified-text); }
.ptw-chip-warn { background: var(--ptw-warning-bg); color: var(--ptw-warning-text); }
.ptw-draft { font-family: Inter, system-ui, sans-serif; font-size: 12px; font-weight: 600; padding: 1px 8px; border-radius: 999px; background: var(--ptw-warning-bg); color: var(--ptw-warning-text); vertical-align: middle; }

@media (max-width: 760px) {
  #ptw-right { border-left: none; border-top: 1px solid var(--ptw-border-soft); }
  #roles .wrap { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .ptw-brand { font-size: 26px; }
  .ptw-banner { padding: 18px 20px; }
}
@media (prefers-reduced-motion: reduce) {
  * { transition: none !important; animation: none !important; }
}
/* field titles on the left read like the "Try a sample page" title */
#ptw-left [data-testid="block-info"], #ptw-left label > span:first-child { font-weight: 600; color: var(--ptw-text); }
"""
