import threading

import pytest

from arena_clone.battle import store
from arena_clone.models import AppError, Battle


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "arena.db"
    store.init(path)
    return path


def battle(id="b1", status="pending", a="m1", b="m2"):
    return Battle(id=id, prompt="a prompt", model_a=a, model_b=b, answer_a="answer A", answer_b="answer B", status=status)


def test_a_saved_battle_can_be_read_back_exactly(db):
    store.create_battle(db, battle())
    assert store.get_battle(db, "b1") == battle()


def test_an_unknown_battle_is_none(db):
    assert store.get_battle(db, "nope") is None


def test_init_can_run_twice_without_losing_data(db):
    store.create_battle(db, battle())
    store.init(db)
    assert store.get_battle(db, "b1") is not None


def test_a_vote_is_saved_and_marks_the_battle_voted(db):
    store.create_battle(db, battle())
    store.record_vote(db, "b1", "tie")
    assert store.get_battle(db, "b1").status == "voted"
    assert store.all_votes(db) == [{"model_a": "m1", "model_b": "m2", "choice": "tie"}]


def test_a_second_vote_on_the_same_battle_is_refused(db):
    store.create_battle(db, battle())
    store.record_vote(db, "b1", "a")
    with pytest.raises(AppError, match="already voted"):
        store.record_vote(db, "b1", "b")
    assert len(store.all_votes(db)) == 1


def test_an_unknown_battle_cannot_be_voted_on(db):
    with pytest.raises(AppError, match="not found"):
        store.record_vote(db, "nope", "a")


def test_a_void_battle_cannot_be_voted_on(db):
    store.create_battle(db, battle(status="void"))
    with pytest.raises(AppError, match="no answers"):
        store.record_vote(db, "b1", "a")
    assert store.all_votes(db) == []


def test_an_unknown_choice_is_refused_and_nothing_is_saved(db):
    store.create_battle(db, battle())
    with pytest.raises(AppError, match="choose"):
        store.record_vote(db, "b1", "maybe")
    assert store.get_battle(db, "b1").status == "pending"


def test_votes_keep_the_order_the_models_were_shown_in(db):
    store.create_battle(db, battle(id="x", a="m2", b="m1"))
    store.record_vote(db, "x", "a")
    assert store.all_votes(db) == [{"model_a": "m2", "model_b": "m1", "choice": "a"}]


def test_two_threads_voting_on_one_battle_save_exactly_one_vote(db):
    store.create_battle(db, battle())
    barrier = threading.Barrier(2)
    outcomes = []

    def vote():
        barrier.wait()
        try:
            store.record_vote(db, "b1", "a")
            outcomes.append("saved")
        except AppError:
            outcomes.append("refused")

    threads = [threading.Thread(target=vote) for _ in range(2)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(outcomes) == ["refused", "saved"]
    assert len(store.all_votes(db)) == 1


def test_many_threads_can_vote_on_different_battles_without_a_locked_database(db):
    for i in range(20):
        store.create_battle(db, battle(id=f"b{i}"))
    errors = []

    def vote(i):
        try:
            store.record_vote(db, f"b{i}", "a")
        except Exception as e:  # any failure, including "database is locked", fails the test below
            errors.append(repr(e))

    threads = [threading.Thread(target=vote, args=(i,)) for i in range(20)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert errors == [] and len(store.all_votes(db)) == 20
