from arena_clone.battle.clean import clean_answer


def test_a_normal_answer_is_only_trimmed():
    assert clean_answer("  Hello there.\n") == "Hello there."


def test_a_think_block_is_removed():
    assert clean_answer("<think>let me plan</think>The answer is 4.") == "The answer is 4."


def test_several_think_blocks_and_upper_case_tags_are_removed():
    assert clean_answer("<THINK>a</THINK>One <think>\nb\n</think>Two") == "One Two"


def test_reasoning_that_ends_without_an_opening_tag_is_removed():
    assert clean_answer("planning the answer</think>Final text") == "Final text"


def test_an_unfinished_think_block_removes_the_rest():
    assert clean_answer("Start <think>never finished") == "Start"


def test_none_and_empty_give_an_empty_string():
    assert clean_answer(None) == "" and clean_answer("") == ""
