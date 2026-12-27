from types import SimpleNamespace

import httpx
import openai
import pytest

from arena_clone.config import LABELS, MAX_TOKENS, PAIR, PARAMS, SYSTEM_PROMPT
from arena_clone.battle.groq_client import ask, list_models
from arena_clone.models import AppError

SECRET = "gsk_secret_123"


def chat_client(content="an answer", finish="stop", headers=None, error=None):
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        if error is not None:
            raise error
        response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content), finish_reason=finish)])
        return SimpleNamespace(headers=headers if headers is not None else {}, parse=lambda: response)

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(with_raw_response=SimpleNamespace(create=create))))
    client.calls = calls
    return client


def models_client(ids=(), error=None):
    def listing():
        if error is not None:
            raise error
        return SimpleNamespace(data=[SimpleNamespace(id=i) for i in ids])

    return SimpleNamespace(models=SimpleNamespace(list=listing))


def status_error(cls, status):
    response = httpx.Response(status, request=httpx.Request("POST", "https://example.test"))
    return cls(f"boom {SECRET}", response=response, body=None)


def test_a_question_goes_out_with_the_shared_system_prompt_the_cap_and_the_models_own_settings():
    client = chat_client()
    ask(PAIR[1], "What is a hash map?", "key", client=client)
    call = client.calls[0]
    assert call["model"] == PAIR[1]
    assert call["messages"] == [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": "What is a hash map?"}]
    assert call["max_completion_tokens"] == MAX_TOKENS
    assert call["extra_body"] == PARAMS[PAIR[1]]


def test_each_model_gets_its_own_reasoning_settings():
    first, second = chat_client(), chat_client()
    ask(PAIR[0], "q", "key", client=first)
    ask(PAIR[1], "q", "key", client=second)
    assert first.calls[0]["extra_body"] == {"include_reasoning": False, "reasoning_effort": "low"}
    assert second.calls[0]["extra_body"] == {"reasoning_effort": "none"}


def test_the_answer_carries_the_text_and_the_requests_left_from_the_headers():
    answer = ask(PAIR[0], "q", "key", client=chat_client("hello", headers={"x-ratelimit-remaining-requests": "66"}))
    assert (answer.text, answer.truncated, answer.requests_left) == ("hello", False, 66)


def test_a_missing_or_odd_header_means_unknown_not_a_crash():
    assert ask(PAIR[0], "q", "key", client=chat_client()).requests_left is None
    assert ask(PAIR[0], "q", "key", client=chat_client(headers={"x-ratelimit-remaining-requests": "soon"})).requests_left is None


def test_an_answer_cut_at_the_length_cap_is_marked_truncated():
    assert ask(PAIR[0], "q", "key", client=chat_client(finish="length")).truncated is True


@pytest.mark.parametrize("content", [None, "", "   \n"])
def test_an_empty_answer_is_an_error_that_names_the_model(content):
    with pytest.raises(AppError, match="empty answer") as info:
        ask(PAIR[0], "q", "key", client=chat_client(content))
    assert LABELS[PAIR[0]] in str(info.value)


def test_a_blank_key_is_refused_before_any_request():
    client = chat_client()
    with pytest.raises(AppError, match="console.groq.com"):
        ask(PAIR[0], "q", "  ", client=client)
    assert client.calls == []


@pytest.mark.parametrize(
    "error, fragment",
    [
        (status_error(openai.AuthenticationError, 401), "rejected the API key"),
        (status_error(openai.RateLimitError, 429), "rate limit"),
        (status_error(openai.NotFoundError, 404), "not available for this key"),
        (status_error(openai.PermissionDeniedError, 403), "not available for this key"),
        (openai.APITimeoutError(request=httpx.Request("POST", "https://example.test")), "took too long"),
        (openai.APIConnectionError(request=httpx.Request("POST", "https://example.test")), "could not reach Groq"),
        (status_error(openai.InternalServerError, 500), "status 500"),
    ],
)
def test_provider_errors_become_fixed_messages_that_never_contain_the_key(error, fragment):
    with pytest.raises(AppError) as info:
        ask(PAIR[0], "q", "key", client=chat_client(error=error))
    assert fragment in str(info.value)
    assert SECRET not in str(info.value) and "boom" not in str(info.value)


def test_the_model_list_returns_the_ids():
    assert list_models("key", client=models_client(["a", "b"])) == ["a", "b"]


def test_a_model_list_failure_is_a_fixed_message_too():
    with pytest.raises(AppError, match="rejected the API key") as info:
        list_models("key", client=models_client(error=status_error(openai.AuthenticationError, 401)))
    assert SECRET not in str(info.value)


def test_listing_models_with_no_key_explains_how_to_get_one():
    with pytest.raises(AppError, match="console.groq.com"):
        list_models("", client=models_client())
