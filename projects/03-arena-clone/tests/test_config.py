from pathlib import Path

from arena_clone.config import KEY_HELP, LABELS, PAIR, PARAMS, SYSTEM_PROMPT, db_path


def test_the_pair_is_two_different_models():
    assert len(PAIR) == 2 and PAIR[0] != PAIR[1]


def test_every_model_in_the_pair_has_a_label_and_request_settings():
    for model in PAIR:
        assert model in LABELS and model in PARAMS
    assert LABELS[PAIR[0]] != LABELS[PAIR[1]]


def test_the_shared_system_prompt_names_no_model():
    text = SYSTEM_PROMPT.lower()
    for model in PAIR:
        assert model.lower() not in text and LABELS[model].lower() not in text


def test_the_key_help_says_where_to_create_a_key():
    assert "console.groq.com" in KEY_HELP and ".env" in KEY_HELP


def test_the_database_path_can_be_set_from_the_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("ARENA_DB", str(tmp_path / "x.db"))
    assert db_path() == tmp_path / "x.db"
    monkeypatch.delenv("ARENA_DB")
    assert db_path().name == "arena.db" and isinstance(db_path(), Path)
