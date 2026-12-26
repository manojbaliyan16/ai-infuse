"""The look of the screen: a deep blue desk with the cited page lit on it.

It exists to keep design choices in one place, apart from what the app does.
"""

# (110) Import Gradio's theme builder.
import gradio as gr

# (111) Fonts and colours. The same values are used in light and dark mode, the desk is always dark.
_COLOURS = {
    "body_background_fill": "#0b1440", "body_text_color": "#ffffff", "body_text_color_subdued": "#b9c3f0",
    "background_fill_primary": "#111d55", "background_fill_secondary": "#16246a",
    "block_background_fill": "#111d55", "block_border_color": "#2c3b80", "border_color_primary": "#2c3b80",
    "block_label_background_fill": "#111d55", "block_label_text_color": "#b9c3f0",
    "block_title_text_color": "#ffffff", "input_background_fill": "#16246a",
    "button_primary_background_fill": "#ffd23f", "button_primary_background_fill_hover": "#ffe07a",
    "button_primary_text_color": "#161200", "button_secondary_background_fill": "#1c2b75",
    "button_secondary_background_fill_hover": "#26378f", "button_secondary_text_color": "#ffffff",
    "color_accent_soft": "#26378f",
}
THEME = gr.themes.Base(
    font=[gr.themes.GoogleFont("Instrument Sans"), "system-ui", "sans-serif"],
).set(**_COLOURS, **{f"{name}_dark": value for name, value in _COLOURS.items() if name != "color_accent_soft"})

# (112) The lit desk, the headline, the page sheets and the highlighter.
CSS = """
html { background: #0b1440; }
body, gradio-app { background: radial-gradient(900px 700px at 70% 25%, #2d46b9 0, #13205a 45%, #0b1440 100%) fixed !important; }
.gradio-container { max-width: 1360px !important; background: transparent !important; }
#title h1 { font-family: 'Fraunces', Georgia, serif; font-weight: 600; font-size: clamp(2.2rem, 4vw, 3.6rem);
            line-height: 1.05; letter-spacing: -0.02em; margin: 8px 0; }
#title p { color: #b9c3f0; max-width: 46ch; }
.sheet { margin: 0 0 24px; }
.sheet figcaption, .slip header { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 8px; }
.sheet figcaption span, .slip header span { overflow-wrap: anywhere; }
.sheet mark, .slip mark { background: #ffd23f; color: #161200; font-weight: 700; padding: 4px 12px; border-radius: 4px; white-space: nowrap; }
.leaf { position: relative; background: #fff; border-radius: 4px; box-shadow: 0 40px 90px -20px #000a, 0 0 110px -20px #ffe9a366; }
.leaf img { display: block; width: 100%; border-radius: 4px; }
.hl { position: absolute; background: #ffd23f; mix-blend-mode: multiply; border-radius: 2px;
      transform: scaleX(0); transform-origin: left; animation: sweep .7s cubic-bezier(.3,.7,.2,1) forwards; }
@keyframes sweep { to { transform: scaleX(1); } }
.slip { border: 1px solid #2c3b80; border-radius: 8px; padding: 12px 16px; margin-bottom: 12px; }
.slip p { white-space: pre-wrap; max-height: 14rem; overflow-y: auto; margin: 0; }
.empty { border: 1px dashed #4a5cb0; border-radius: 8px; padding: 80px 32px; min-height: 620px; display: grid; place-content: center; text-align: center; color: #b9c3f0;
         font-family: 'Fraunces', Georgia, serif; font-size: 1.4rem; }
footer { display: none !important; }
.gradio-container pre, .gradio-container pre code, .gradio-container code { background: #0b1440 !important; color: #dbe1ff !important; }
button:focus-visible { outline: 2px solid #ffd23f !important; outline-offset: 2px; }
@media (prefers-reduced-motion: reduce) { .hl { animation: none; transform: scaleX(1); } }
"""

HEAD = '<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&display=swap" rel="stylesheet">'
