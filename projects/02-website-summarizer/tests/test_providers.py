from types import SimpleNamespace

import anthropic
import httpx
import openai
import pytest

from summarizer.models import AppError, EmptyAnswerError
from summarizer.answering.providers import PROVIDERS, generate

SECRET = "sk-secret-123"


def openai_client(answer="hello", error=None):
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        if error is not None:
            raise error
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=answer))])

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    client.calls = calls
    return client


def anthropic_client(blocks=None, error=None):
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        if error is not None:
            raise error
        return SimpleNamespace(content=blocks)

    client = SimpleNamespace(messages=SimpleNamespace(create=create))
    client.calls = calls
    return client


def status_error(cls, status):
    request = httpx.Request("POST", "https://example.test")
    response = httpx.Response(status, request=request)
    return cls(f"boom {SECRET}", response=response, body=None)


def connection_error(cls):
    return cls(request=httpx.Request("POST", "https://example.test"))


def test_groq_uses_default_model_and_sends_system_then_user():
    client = openai_client("the answer")
    text = generate("groq", "key", "SYS", "USER", client=client)
    assert text == "the answer"
    call = client.calls[0]
    assert call["model"] == PROVIDERS["groq"]["default_model"]
    assert call["messages"] == [{"role": "system", "content": "SYS"}, {"role": "user", "content": "USER"}]


def test_openai_requires_a_model():
    with pytest.raises(AppError, match="choose a model for OpenAI"):
        generate("openai", "key", "SYS", "USER", client=openai_client())


def test_openai_uses_the_model_it_is_given():
    client = openai_client()
    generate("openai", "key", "SYS", "USER", model="my-model", client=client)
    assert client.calls[0]["model"] == "my-model"


def test_anthropic_sends_system_separately_and_joins_text_blocks():
    blocks = [SimpleNamespace(type="text", text="Hello "), SimpleNamespace(type="text", text="world")]
    client = anthropic_client(blocks=blocks)
    assert generate("anthropic", "key", "SYS", "USER", client=client) == "Hello world"
    call = client.calls[0]
    assert call["system"] == "SYS"
    assert call["messages"] == [{"role": "user", "content": "USER"}]
    assert call["max_tokens"] > 0


def test_unknown_provider():
    with pytest.raises(AppError, match="choose a provider"):
        generate("nope", "key", "SYS", "USER")


def test_missing_key():
    with pytest.raises(AppError, match="enter your Groq API key"):
        generate("groq", "   ", "SYS", "USER", client=openai_client())


def test_empty_answer_is_an_error():
    with pytest.raises(EmptyAnswerError, match="empty answer"):
        generate("groq", "key", "SYS", "USER", client=openai_client(answer=None))


@pytest.mark.parametrize(
    "error, message",
    [
        (status_error(openai.AuthenticationError, 401), "rejected the API key"),
        (status_error(openai.RateLimitError, 429), "rate limit"),
        (connection_error(openai.APIConnectionError), "could not reach Groq"),
        (status_error(openai.InternalServerError, 500), "status 500"),
    ],
)
def test_openai_style_errors_are_mapped_to_fixed_messages(error, message):
    with pytest.raises(AppError, match=message) as info:
        generate("groq", "key", "SYS", "USER", client=openai_client(error=error))
    assert SECRET not in str(info.value)


@pytest.mark.parametrize(
    "error, message",
    [
        (status_error(anthropic.AuthenticationError, 401), "rejected the API key"),
        (status_error(anthropic.RateLimitError, 429), "rate limit"),
        (connection_error(anthropic.APIConnectionError), "could not reach Anthropic"),
    ],
)
def test_anthropic_errors_are_mapped_to_fixed_messages(error, message):
    with pytest.raises(AppError, match=message) as info:
        generate("anthropic", "key", "SYS", "USER", client=anthropic_client(error=error))
    assert SECRET not in str(info.value)
