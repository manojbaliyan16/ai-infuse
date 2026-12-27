import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the project folder, for the summarizer package

import gradio as gr
from summarize import summarize

def run(url):
    if url.strip() == "":
        raise gr.Error("Enter a URL first")
    result = summarize(url)
    if result.startswith("Error:"):
        raise gr.Error(result.removeprefix("Error:").strip())

    return result


demo = gr.Interface(
    fn=run,
    inputs=gr.Textbox(label="Website URL"),
    outputs=gr.Markdown(),
    title="Website Summarizer",
    flagging_mode="never",
)


if __name__ == "__main__":
    demo.launch()
