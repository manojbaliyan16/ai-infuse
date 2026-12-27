"""Tests for our agent. A fake model stands in for Groq: no real key, no internet."""

import os

from langchain.messages import AIMessage

# agent.py creates ChatGroq when imported, which needs some key to exist.
os.environ.setdefault("GROQ_API_KEY", "fake-key-for-tests")

from shop_assistant.agents.agent import MAX_ROUNDS, agent  # noqa: E402  (must come after the line above)


class FakeModel:
    """Why: a real model costs requests and answers differently each time. This
    one returns replies we wrote in advance, so a test always behaves the same.
    """

    # ⑮ Store the replies to hand out
    def __init__(self, replies):
        """Why: each test decides what the "model" will say, in order."""
        self.replies = list(replies)
        self.seen = []

    # ⑯ Answer like a model
    def invoke(self, messages):
        """Why: agent() only ever calls invoke, so this is all we need to fake.
        It also keeps what it was sent, so a test can check it.
        """
        self.seen = list(messages)
        return self.replies.pop(0)


# ⑰ The agent runs the tool the model asks for
def test_agent_runs_the_requested_tool():
    """Why: this is the main job of the loop. The fake model first asks for
    get_price, then answers. We check the real tool ran and its result went back.
    """
    ask = AIMessage("", tool_calls=[{"name": "get_price", "args": {"item": "bag"}, "id": "1"}])
    fake = FakeModel([ask, AIMessage("The bag costs ₹1420.")])

    answer = agent("How much is the bag?", llm=fake)

    assert answer == "The bag costs ₹1420."
    assert fake.seen[-1].content == "bag costs ₹1420."


# ⑱ The loop stops at the round limit
def test_agent_stops_after_max_rounds():
    """Why: a confused model could ask for tools forever. This fake never gives
    an answer, so the limit must end the loop.
    """
    ask = AIMessage("", tool_calls=[{"name": "get_price", "args": {"item": "bag"}, "id": "1"}])
    fake = FakeModel([ask] * 10)

    answer = agent("How much is the bag?", llm=fake)

    assert answer.startswith("Sorry")
    assert len(fake.replies) == 10 - MAX_ROUNDS  # only MAX_ROUNDS replies were used
