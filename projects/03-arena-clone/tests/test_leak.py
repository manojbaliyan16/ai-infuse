import pytest

from arena_clone.battle.leak import names_itself


@pytest.mark.parametrize(
    "text",
    ["I was created by OpenAI.", "As Qwen, I think so.", "I am ChatGPT-like.", "Built by Alibaba Cloud.", "I come from Tongyi Lab.", "A GPT based model."],
)
def test_an_answer_that_names_its_maker_is_found(text):
    assert names_itself(text)


@pytest.mark.parametrize("text", ["A hash map stores key-value pairs.", "The QWERTY layout is old.", "An open source tool.", "", None])
def test_other_answers_are_not_flagged(text):
    assert not names_itself(text)
