"""The page layout and the wiring between the controls. All text shown to the user comes from view.py."""
import gradio as gr

from summarizer.answering.engine import run as engine_run
from summarizer.screen.handlers import generate
from summarizer.answering.presets import PRESETS, TONES
from summarizer.answering.providers import PROVIDERS
from summarizer.answering.samples import SAMPLES
from summarizer.screen.view import provider_note_html, render_empty_html, render_role_hint_html

HEADER_HTML = (
    '<header class="ptw-banner">'
    "<div>"
    '<h1 class="ptw-brand">AI Cited Summarizer</h1>'
    '<p class="ptw-tagline">Turn any web page into work you can use, with every fact checked against the page.</p>'
    "</div>"
    '<span class="ptw-badge">Try the samples, no key needed</span>'
    "</header>"
)

FOOTER_HTML = (
    '<footer class="ptw-footer">'
    "<p>Your key is used for one request and is not saved. The page text and your key go only to the provider you choose.</p>"
    "<p>Every fact is checked against a quote on the page, but the model can still misread a quote. Read the evidence before you rely on a result.</p>"
    "</footer>"
)

STYLE_CHOICES = [("Short", "short"), ("Detailed", "detailed"), ("Bullets", "bullets")]
TONE_CHOICES = [("Friendly", "friendly"), ("Snarky", "snarky"), ("Explain like I'm 5", "eli5"), ("Professional", "professional")]
assert [value for _, value in TONE_CHOICES] == list(TONES)  # one button per personality, in the same order


def build_app(run=engine_run, initial_html: str | None = None) -> gr.Blocks:
    def stream(*args):
        yield from generate(*args, run=run)

    with gr.Blocks(title="AI Cited Summarizer", analytics_enabled=False) as demo:
        gr.HTML(HEADER_HTML, elem_id="ptw-header", padding=False)

        with gr.Row(elem_id="ptw-split", equal_height=True):
            with gr.Column(elem_id="ptw-left", scale=5, min_width=320):
                gr.HTML('<p class="ptw-label">Try a sample page</p>', padding=False)
                with gr.Row(elem_classes=["ptw-sample-row"]):
                    sample_buttons = {
                        key: gr.Button(sample.label, elem_id=f"sample-{key}", elem_classes=["ptw-sample"], size="sm", min_width=120)
                        for key, sample in SAMPLES.items()
                    }
                source = gr.Textbox(
                    label="Page link or article text",
                    lines=6,
                    max_lines=6,
                    placeholder="Paste a link like example.com/article, or paste the article text here.",
                    elem_id="source",
                )
                tone = gr.Radio(choices=TONE_CHOICES, value="professional", label="Personality", elem_id="tone")
                role = gr.Radio(
                    choices=[(preset.label, preset.id) for preset in PRESETS.values()],
                    value="general",
                    label="Your role",
                    elem_id="roles",
                )
                role_hint = gr.HTML(render_role_hint_html("general"), elem_id="role-hint", padding=False)
                style = gr.Radio(choices=STYLE_CHOICES, value="short", label="Summary style", elem_id="style")
                with gr.Row():
                    provider = gr.Dropdown(
                        choices=[(config["label"], key) for key, config in PROVIDERS.items()],
                        value="groq",
                        label="Provider",
                        interactive=True,
                        elem_id="provider",
                    )
                    api_key = gr.Textbox(
                        label="API key",
                        type="password",
                        placeholder="Optional for samples",
                        elem_id="api-key",
                    )
                provider_note = gr.HTML(provider_note_html("groq"), elem_id="provider-note", padding=False)
                with gr.Accordion("Advanced", open=False, elem_id="advanced"):
                    model = gr.Textbox(label="Model (optional)", placeholder="Leave blank to use the default", elem_id="model")
                generate_button = gr.Button("Generate", variant="primary", elem_id="generate")

            with gr.Column(elem_id="ptw-right", scale=6, min_width=320):
                result = gr.HTML(initial_html or render_empty_html(), elem_id="result", padding=False)
                download = gr.DownloadButton("Download as .md", interactive=False, elem_id="download")
                with gr.Accordion("Copy as markdown", open=False, elem_id="copy-box"):
                    markdown = gr.Textbox(label="Markdown", buttons=["copy"], interactive=False, lines=8, elem_id="markdown")
        gr.HTML(FOOTER_HTML, elem_id="ptw-footer", padding=False)

        for key, button in sample_buttons.items():
            button.click(lambda text=SAMPLES[key].text: text, None, source, api_name=False)
        provider.change(lambda p: provider_note_html(p), provider, provider_note, api_name=False)
        role.change(
            lambda r: (render_role_hint_html(r), gr.update(visible=(r == "general"))),
            role,
            [role_hint, style],
            api_name=False,
        )
        generate_button.click(
            stream,
            [role, style, tone, provider, api_key, model, source],
            [result, download, markdown],
            api_name="generate",
            show_progress="hidden",
        )
    return demo
