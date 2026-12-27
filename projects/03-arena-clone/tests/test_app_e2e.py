"""Start the real app in this process, call it the way a browser does, and check what comes back.

The client returns only the values it can carry: /battle gives (status, answers, reveal) and a vote gives (status, reveal).
Whether the vote buttons are shown is checked in test_handlers.py and in the real browser (dev/browser_check.py)."""
import json

import pytest
from gradio_client import Client

from arena_clone.battle import store
from app import launch_kwargs
from arena_clone.config import LABELS, PAIR
from arena_clone.models import Answer, AppError
from arena_clone.screen.ui import build_app

KEY = "gsk_secret_e2e_123"


class Coin:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


def fake_ask(fail=None):
    def ask(model, prompt, api_key):
        if fail and model in fail:
            raise AppError(fail[model])
        return Answer(text=f"answer number {PAIR.index(model) + 1} to: {prompt}", requests_left=40)

    return ask


@pytest.fixture
def start(tmp_path):
    servers = []

    def _start(ask=None, coin=0.9):
        demo = build_app(ask=ask or fake_ask(), list_models=lambda key: list(PAIR), db=tmp_path / "arena.db", rng=Coin(coin), env={"GROQ_API_KEY": KEY})
        _, url, _ = demo.launch(prevent_thread_lock=True, quiet=True, **launch_kwargs())
        servers.append(demo)
        return demo, Client(url, verbose=False), tmp_path / "arena.db"

    yield _start
    for demo in servers:
        demo.close()


def test_a_full_battle_from_prompt_to_reveal_and_score(start):
    _, client, db = start()
    status, answers, reveal = client.predict("Explain hash maps", "", api_name="/battle")
    assert "answer number 1 to: Explain hash maps" in answers and "answer number 2 to: Explain hash maps" in answers
    assert "Battles left today at your Groq limit: 40." in status and reveal == ""
    status, reveal = client.predict(api_name="/vote_a")
    assert f"Answer A was <strong>{LABELS[PAIR[0]]}</strong>" in reveal and f"Answer B was <strong>{LABELS[PAIR[1]]}</strong>" in reveal
    assert "Score so far" in reveal and "Too few votes to call a winner" in reveal
    assert store.all_votes(db) == [{"model_a": PAIR[0], "model_b": PAIR[1], "choice": "a"}]


def test_when_the_position_is_swapped_a_vote_for_a_counts_for_the_other_model(start):
    _, client, db = start(coin=0.1)
    client.predict("q", "", api_name="/battle")
    _, reveal = client.predict(api_name="/vote_a")
    assert f"Answer A was <strong>{LABELS[PAIR[1]]}</strong>" in reveal
    assert store.all_votes(db) == [{"model_a": PAIR[1], "model_b": PAIR[0], "choice": "a"}]


def test_nothing_before_the_vote_names_a_model_in_the_battle_results_or_the_page(start):
    demo, client, _ = start()
    shown = json.dumps(client.predict("Who are you?", "", api_name="/battle")) + json.dumps(demo.get_config_file(), default=str)
    for model in PAIR:
        assert model not in shown and LABELS[model] not in shown
    assert "gpt-oss" not in shown.lower() and "qwen" not in shown.lower()


def test_a_second_vote_is_refused_and_counts_once(start):
    _, client, db = start()
    client.predict("q", "", api_name="/battle")
    client.predict(api_name="/vote_a")
    status, reveal = client.predict(api_name="/vote_b")
    assert 'role="alert"' in status and "already voted" in status and reveal == ""
    assert len(store.all_votes(db)) == 1


def test_a_failing_model_gives_an_alert_and_no_vote_is_possible(start):
    _, client, db = start(ask=fake_ask(fail={PAIR[1]: "Qwen 3.8 27B (Alibaba Cloud) hit Groq's rate limit"}))
    status, answers, reveal = client.predict("q", "", api_name="/battle")
    assert 'role="alert"' in status and "rate limit" in status and answers == ""
    status, _ = client.predict(api_name="/vote_a")
    assert "Start a battle first" in status
    assert store.all_votes(db) == []


def test_the_key_is_never_in_the_page_config_the_answers_the_logs_or_the_database(start, capfd):
    demo, client, db = start()
    results = json.dumps(client.predict("q", "", api_name="/battle")) + json.dumps(client.predict(api_name="/vote_tie"))
    logs = capfd.readouterr()
    assert KEY not in results and KEY not in json.dumps(demo.get_config_file(), default=str)
    assert KEY not in logs.out and KEY not in logs.err and KEY.encode() not in db.read_bytes()


def test_launch_settings_turn_off_the_api_footer_and_include_the_arena_styles():
    settings = launch_kwargs()
    assert settings["footer_links"] == [] and settings["show_error"] is False
    assert ".arena-grid" in settings["css"] and ".ptw-banner" in settings["css"]
