import anthropic
import openai
from openai import OpenAI

from summarizer.models import AppError, EmptyAnswerError

PROVIDERS = {
    "groq": {
        "label": "Groq",
        "kind": "openai",
        "base_url": "https://api.groq.com/openai/v1",
        "default_model": "openai/gpt-oss-120b",
        "live_tested": True,
    },
    "openai": {
        "label": "OpenAI",
        "kind": "openai",
        "base_url": None,
        "default_model": None,  # the user must choose a model
        "live_tested": False,
    },
    "anthropic": {
        "label": "Anthropic",
        "kind": "anthropic",
        "base_url": None,
        "default_model": "claude-sonnet-5-5",
        "live_tested": False,
    },
}


def generate(provider: str, api_key: str, system: str, user: str, model: str | None = None, client=None) -> str:
    """Send one system and one user message, return the text answer.

    Provider errors are mapped to fixed messages. The raw error is never shown or logged,
    because SDK authentication errors can echo part of the key.
    """
    config = PROVIDERS.get(provider)
    if config is None:
        raise AppError("choose a provider from the list")
    label = config["label"]
    if not api_key or not api_key.strip():
        raise AppError(f"enter your {label} API key")
    model = model or config["default_model"]
    if not model:
        raise AppError(f"choose a model for {label}")

    try:
        if config["kind"] == "openai":
            client = client or OpenAI(api_key=api_key.strip(), base_url=config["base_url"])
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            )
            text = response.choices[0].message.content
        else:
            client = client or anthropic.Anthropic(api_key=api_key.strip())
            response = client.messages.create(
                model=model,
                max_tokens=4096,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            text = "".join(block.text for block in response.content if block.type == "text")
    except (openai.AuthenticationError, anthropic.AuthenticationError):
        raise AppError(f"{label} rejected the API key, check the key and try again") from None
    except (openai.RateLimitError, anthropic.RateLimitError):
        raise AppError(f"{label} says the rate limit was reached, wait a moment and try again") from None
    except (openai.APIConnectionError, anthropic.APIConnectionError):
        raise AppError(f"could not reach {label}, check your internet") from None
    except (openai.APIStatusError, anthropic.APIStatusError) as e:
        raise AppError(f"{label} returned an error (status {e.status_code})") from None

    if not text or not text.strip():
        raise EmptyAnswerError(f"{label} returned an empty answer")
    return text
