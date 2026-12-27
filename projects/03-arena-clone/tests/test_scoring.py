import pytest

from arena_clone.config import LABELS, PAIR
from arena_clone.battle.scoring import standings, verdict, wilson_interval

A, B = PAIR


def vote(choice, shown_a=A, shown_b=B):
    return {"model_a": shown_a, "model_b": shown_b, "choice": choice}


def test_the_wilson_interval_matches_the_standard_reference_values():
    # 8 of 10 and 5 of 10 at 95 percent: the textbook values, worked out by hand, not taken from this code
    low, high = wilson_interval(8, 10)
    assert (round(low, 3), round(high, 3)) == (0.490, 0.943)
    low, high = wilson_interval(5, 10)
    assert (round(low, 3), round(high, 3)) == (0.237, 0.763)
    low, high = wilson_interval(0, 10)
    assert low == pytest.approx(0, abs=1e-9) and round(high, 3) == 0.278


def test_no_decisive_votes_gives_no_interval():
    assert wilson_interval(0, 0) is None


def test_a_vote_for_a_or_b_is_credited_to_the_model_that_was_shown_there():
    table = standings([vote("a"), vote("b", shown_a=B, shown_b=A)], PAIR)  # the second vote: A was shown in position b
    assert (table[A].wins, table[A].losses) == (2, 0)
    assert (table[B].wins, table[B].losses) == (0, 2)


def test_the_position_a_model_wins_for_either_model():
    table = standings([vote("a", shown_a=B, shown_b=A)], PAIR)
    assert table[B].wins == 1 and table[A].losses == 1


def test_ties_and_both_bad_do_not_change_the_win_rate():
    table = standings([vote("tie"), vote("both_bad"), vote("a")], PAIR)
    assert table[A].ties == 1 and table[A].both_bad == 1
    assert table[A].decisive == 1 and table[A].win_rate == 1.0 and table[B].win_rate == 0.0


def test_win_rate_and_interval_for_three_wins_and_one_loss():
    table = standings([vote("a"), vote("a"), vote("a"), vote("b")], PAIR)
    assert table[A].win_rate == 0.75 and table[B].win_rate == 0.25
    # Wilson, 3 of 4 at 95 percent, worked by hand: 0.3006 to 0.9544
    assert (round(table[A].low, 3), round(table[A].high, 3)) == (0.301, 0.954)


def test_no_votes_gives_empty_standings():
    table = standings([], PAIR)
    assert table[A].win_rate is None and table[A].low is None and table[A].decisive == 0


def test_votes_about_other_models_are_ignored():
    table = standings([vote("a", shown_a="x/other", shown_b=B)], PAIR)
    assert table[A].wins == 0 and table[B].losses == 0


def test_the_verdict_asks_for_more_votes_below_twenty():
    table = standings([vote("a")] * 19, PAIR)
    assert "Too few votes" in verdict(table, LABELS) and "19 decisive" in verdict(table, LABELS)


def test_the_verdict_names_a_leader_only_when_the_intervals_do_not_overlap():
    clear = standings([vote("a")] * 18 + [vote("b")] * 2, PAIR)  # 18 of 20 against 2 of 20: 0.699 to 0.972 against 0.028 to 0.301
    assert LABELS[A] in verdict(clear, LABELS) and "do not overlap" in verdict(clear, LABELS)
    close = standings([vote("a")] * 11 + [vote("b")] * 9, PAIR)
    assert verdict(close, LABELS).startswith("No clear winner yet")


def test_the_verdict_says_one_decisive_vote_in_the_singular():
    one = verdict(standings([vote("a")], PAIR), LABELS)
    assert "1 decisive vote," in one and "1 decisive votes" not in one
    assert "0 decisive votes" in verdict(standings([], PAIR), LABELS)
