"""The chat screen. It only shows messages: the thinking happens in the agent."""

import gradio as gr
from groq import APIError

from agent import agent  # or: from agent_prebuilt import agent
from theme import CSS, HEAD, header


# ⑫ Turn Gradio's history into plain messages
def to_messages(history):
    """Why: Gradio stores each message with extra fields, and its text as a list
    of parts. The model needs only who spoke (role) and what was said (text).
    """
    messages = []
    for turn in history:
        content = turn["content"]
        if not isinstance(content, str):
            content = " ".join(p["text"] for p in content if p.get("type") == "text")
        messages.append({"role": turn["role"], "content": content})
    return messages


# ⑬ The chat function
def chat(message, history):
    """Why: connects the screen to the agent. Gradio calls it for each new
    message and shows the text it returns. A Groq failure (rate limit, no
    network, bad key) becomes a short message instead of a crash.
    """
    try:
        return agent(message, to_messages(history))
    except APIError as error:
        print(f"Groq error: {error}")
        raise gr.Error("The model is not reachable right now. Please try again.")


# ⑭ The screen
# Why: chat is only a function. ChatInterface builds the chat window around it.
# The sign, shelf and colours come from theme.py.
with gr.Blocks(title="Smart Shop Assistant") as demo:
    gr.HTML(header())
    gr.ChatInterface(
        fn=chat,
        chatbot=gr.Chatbot(elem_id="shop-chat", height=430, show_label=False,
                           placeholder="### Namaste! What are you looking for?"),
        textbox=gr.Textbox(elem_id="shop-input", placeholder="Ask about shoes, hat, bag, shorts or pants",
                           submit_btn=True, show_label=False),
        examples=["How much is the bag?", "Is the hat available?",
                  "What can I buy under 1000 rupees?"],
    )

if __name__ == "__main__":
    demo.launch(share=True, theme=gr.themes.Base(), css=CSS, head=HEAD)  # creates a public share link
