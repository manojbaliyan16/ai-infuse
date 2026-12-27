"""Invented answers for testing dev tools. Not model output; never use anything recorded from these in the README."""
import time

from arena_clone.config import PAIR
from arena_clone.models import Answer

ANSWERS = {
    PAIR[0]: "A hash map stores values under keys.\n\nIt runs a hash function on the key to pick a bucket, so a lookup usually takes the same short time however many items are stored.\n\nTwo keys can land in one bucket. This is called a collision, and the map has a rule to handle it.",
    PAIR[1]: "A hash map is a table that finds a value from its key very quickly.\n\nIt turns the key into a number, uses the number as a position, and reads the value at that position.",
}


def fake_ask(model, prompt, api_key):
    time.sleep(1.5)
    return Answer(text=ANSWERS[model], requests_left=64 if model == PAIR[0] else 97)
