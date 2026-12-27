"""The only module that talks to Groq. Provider errors become fixed messages: the raw SDK error can echo part of the key."""
import openai
from openai import OpenAI

from arena_clone.config import KEY_HELP, LABELS, MAX_TOKENS, PARAMS, SYSTEM_PROMPT
from arena_clone.models import Answer, AppError

BASE_URL = "https://api.groq.com/openai/v1"


def make_client(api_key: str) -> OpenAI:
    return OpenAI(api_key=api_key.strip(), base_url=BASE_URL, max_retries=0, timeout=60)


def _translate(error: openai.OpenAIError, label: str) -> AppError:
    if isinstance(error, openai.AuthenticationError):
        return AppError("Groq rejected the API key, check the key and try again")
    if isinstance(error, openai.RateLimitError):
        return AppError(f"{label} hit Groq's rate limit. Wait a minute, or try tomorrow if the daily limit is used up")
    if isinstance(error, (openai.NotFoundError, openai.PermissionDeniedError)):
        return AppError(f"{label} is not available for this key")
    if isinstance(error, openai.APITimeoutError):
        return AppError(f"{label} took too long to answer (60 second limit)")
    if isinstance(error, openai.APIConnectionError):
        return AppError("could not reach Groq, check your internet")
    if isinstance(error, openai.APIStatusError):
        return AppError(f"{label} returned an error (status {error.status_code})")
    return AppError(f"the request to {label} failed ({type(error).__name__})")


def _requests_left(headers) -> int | None:
    value = headers.get("x-ratelimit-remaining-requests")
    return int(value) if value is not None and str(value).isdigit() else None


def list_models(api_key: str, client=None) -> list[str]:
    if not api_key or not api_key.strip():
        raise AppError(KEY_HELP)
    client = client or make_client(api_key)
    try:
        return [model.id for model in client.models.list().data]
    except openai.OpenAIError as e:
        raise _translate(e, "Groq") from None


def ask(model: str, prompt: str, api_key: str, client=None) -> Answer:
    """One prompt to one model. Same system prompt and answer cap for every model."""
    label = LABELS.get(model, model)
    if not api_key or not api_key.strip():
        raise AppError(KEY_HELP)
    client = client or make_client(api_key)
    try:
        raw = client.chat.completions.with_raw_response.create(
            model=model,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
            max_completion_tokens=MAX_TOKENS,
            extra_body=PARAMS.get(model, {}),
        )
        response = raw.parse()
    except openai.OpenAIError as e:
        raise _translate(e, label) from None
    choice = response.choices[0]
    text = choice.message.content
    if not text or not text.strip():
        raise AppError(f"{label} returned an empty answer")
    return Answer(text=text, truncated=choice.finish_reason == "length", requests_left=_requests_left(raw.headers))
