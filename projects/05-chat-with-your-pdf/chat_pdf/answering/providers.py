"""Choosing the language model from the user's own key.

It exists so everyone can use their own Groq or OpenAI key, and the rest of the app never needs to know which.
"""

# (75) Import the two chat models and load the keys from .env.
import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI

load_dotenv()

# (76) What each provider needs: its key, the variable that changes its model, the default model and the class.
PROVIDERS = {
    "groq": ("GROQ_API_KEY", "GROQ_MODEL", "openai/gpt-oss-120b", ChatGroq),
    "openai": ("OPENAI_API_KEY", "OPENAI_MODEL", "gpt-4o-mini", ChatOpenAI),
    "gemini": ("GOOGLE_API_KEY", "GEMINI_MODEL", "gemini-2.5-flash", ChatGoogleGenerativeAI),
}


# (77) Say whether strangers can reach this app.
def is_shared():
    """What: true with a public share link or on Hugging Face Spaces.

    Why: there, the owner's key in .env must never pay for visitors.

    @return: True or False
    """
    return os.getenv("SHARE") == "1" or bool(os.getenv("SPACE_ID"))


# (78) Build the model for whichever key the user has.
def get_llm(api_key=None):
    """What: returns a chat model for Groq or OpenAI, based on the keys in the environment.

    Why: each user brings their own key. LLM_PROVIDER picks one when both are set, otherwise Groq comes first.
    Temperature is 0 so answers stick to the documents.

    @param api_key: A key the user typed on the screen, used instead of the environment
    @return: A ChatGroq or ChatOpenAI model
    """
    if api_key:
        # Groq keys start with gsk_, so the key itself says which provider it belongs to.
        # Each provider's keys start differently, so the key itself says which one it belongs to.
        name = "groq" if api_key.startswith("gsk_") else "gemini" if api_key.startswith("AIza") else "openai"
        _, model_name, default_model, chat_class = PROVIDERS[name]
        return chat_class(model=os.getenv(model_name) or default_model, temperature=0, api_key=api_key)
    if is_shared():
        raise ValueError("Paste your own Groq or OpenAI key in the key box first.")

    wanted = os.getenv("LLM_PROVIDER", "").strip().lower()
    if wanted and wanted not in PROVIDERS:
        raise ValueError(f"LLM_PROVIDER must be one of: {', '.join(PROVIDERS)}. It is '{wanted}'.")

    for name in [wanted] if wanted else PROVIDERS:
        key_name, model_name, default_model, chat_class = PROVIDERS[name]
        if os.getenv(key_name):
            return chat_class(model=os.getenv(model_name) or default_model, temperature=0)

    needed = PROVIDERS[wanted][0] if wanted else "GROQ_API_KEY or OPENAI_API_KEY (or GOOGLE_API_KEY)"
    raise ValueError(f"No API key found. Add {needed} to your .env file.")
