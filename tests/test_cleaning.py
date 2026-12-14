"""
pytest cases for the project-sheet test cases (not-out innings, ties in rank, missing balls)
plus the cricket rules the KPIs depend on. Each test builds a tiny made-up match.
Run:  python -m pytest -q
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from data_cleaning import (build_star_schema, clean_deliveries, clean_matches,  # noqa: E402
                           compute_player_batting_summary, ratio_2dp)

A, B = "Chennai Super Kings", "Mumbai Indians"


def match(mid=1):
    return pd.DataFrame([{
        "id": mid, "season": "2024", "city": "Chennai", "date": "2024-04-01", "match_type": "League",
        "player_of_match": "Bat1", "venue": "MA Chidambaram Stadium", "team1": A, "team2": B,
        "toss_winner": A, "toss_decision": "bat", "winner": A, "result": "runs", "result_margin": 10,
        "target_runs": 150, "target_overs": 20, "super_over": "N", "method": np.nan,
        "umpire1": "U1", "umpire2": "U2"}])


def ball(over, b, batter, runs=0, extra=0, extras_type=np.nan, wicket=0, dismissed=np.nan, kind=np.nan,
         bowler="Bowl1", non_striker="Bat2", inning=1):
    return {"match_id": 1, "inning": inning, "batting_team": A, "bowling_team": B, "over": over, "ball": b,
            "batter": batter, "bowler": bowler, "non_striker": non_striker, "batsman_runs": runs,
            "extra_runs": extra, "total_runs": runs + extra, "extras_type": extras_type, "is_wicket": wicket,
            "player_dismissed": dismissed, "dismissal_kind": kind, "fielder": np.nan}


def build(balls):
    m = clean_matches(match())
    d, anomalies = clean_deliveries(pd.DataFrame(balls), {1})
    return build_star_schema(m, d), anomalies


def career(tables, name):
    s = tables["summary_career_batting"]
    return s[s.player_name == name].iloc[0]


# ---- Test case 1: not-out innings ---------------------------------------------------------------
def test_not_out_batter_has_no_average_not_zero():
    t, _ = build([ball(0, 1, "Bat1", runs=4), ball(0, 2, "Bat1", runs=6)])
    row = career(t, "Bat1")
    assert row.total_runs == 10 and row.dismissals == 0 and row.not_outs == 1
    assert np.isnan(row.batting_average)          # undefined, not 0 and not 10


def test_average_divides_by_dismissals_not_innings():
    # 161 runs, 11 innings, 3 dismissals -> 53.67 (MS Dhoni 2024 shape)
    fact = pd.DataFrame({"batting_inning_id": range(11), "match_id": range(11), "player_id": 1,
                         "runs_scored": [0, 0, 1] + [20] * 8, "balls_faced": 7, "fours": 0, "sixes": 0,
                         "is_dismissed": [1] * 3 + [0] * 8, "is_not_out": [0] * 3 + [1] * 8,
                         "is_fifty": 0, "is_hundred": 0})
    out = compute_player_batting_summary(fact, pd.DataFrame({"player_id": [1], "player_name": ["X"]}))
    assert out.total_runs[0] == 161 and out.batting_average[0] == 53.67


def test_non_striker_run_out_counts_for_non_striker():
    t, _ = build([ball(0, 1, "Bat1", runs=1, wicket=1, dismissed="Bat2", kind="run out")])
    assert career(t, "Bat2").dismissals == 1
    assert career(t, "Bat1").dismissals == 0
    assert t["fact_bowling_innings"].wickets_taken.sum() == 0    # run out is not the bowler's wicket


def test_retired_hurt_is_not_a_dismissal():
    t, _ = build([ball(0, 1, "Bat1", wicket=1, dismissed="Bat1", kind="retired hurt")])
    assert career(t, "Bat1").dismissals == 0


# ---- Test case 2: ties in rank -----------------------------------------------------------------
def test_tied_runs_share_rank_and_dense_rank_has_no_gap():
    fact = pd.DataFrame({"batting_inning_id": range(4), "match_id": range(4), "player_id": [1, 2, 3, 4],
                         "runs_scored": [100, 80, 80, 50], "balls_faced": 50, "fours": 0, "sixes": 0,
                         "is_dismissed": 1, "is_not_out": 0, "is_fifty": 0, "is_hundred": 0})
    players = pd.DataFrame({"player_id": [1, 2, 3, 4], "player_name": list("ABCD")})
    out = compute_player_batting_summary(fact, players).set_index("player_name")
    assert list(out.loc[list("ABCD"), "career_rank_comp"]) == [1, 2, 2, 4]     # RANK()
    assert list(out.loc[list("ABCD"), "career_rank_dense"]) == [1, 2, 2, 3]    # DENSE_RANK()


# ---- Test case 3: missing ball data -----------------------------------------------------------
def test_missing_or_invalid_balls_are_quarantined_not_zero_filled():
    t, anomalies = build([ball(0, 1, "Bat1", runs=4), ball(0, np.nan, "Bat1", runs=6),
                          ball(-1, 2, "Bat1", runs=1)])
    assert len(anomalies) == 2
    row = career(t, "Bat1")
    assert row.total_runs == 4 and row.balls_faced == 1     # bad rows removed, not counted as 0-ball balls


# ---- cricket rules behind the KPIs --------------------------------------------------------------
def test_wides_not_balls_faced_but_no_balls_are():
    t, _ = build([ball(0, 1, "Bat1", extra=1, extras_type="wides"),
                  ball(0, 2, "Bat1", runs=4, extra=1, extras_type="noballs"),
                  ball(0, 3, "Bat1", runs=2)])
    row = career(t, "Bat1")
    assert row.balls_faced == 2 and row.total_runs == 6
    bowl = t["fact_bowling_innings"].iloc[0]
    assert bowl.legal_balls_bowled == 1                     # wide and no-ball are not legal deliveries
    assert bowl.runs_conceded == 1 + 5 + 2                  # wide + no-ball runs go to the bowler


def test_byes_and_legbyes_not_charged_to_bowler():
    t, _ = build([ball(0, 1, "Bat1", extra=4, extras_type="byes"), ball(0, 2, "Bat1", extra=1, extras_type="legbyes")])
    assert t["fact_bowling_innings"].iloc[0].runs_conceded == 0


def test_super_over_balls_excluded_from_stats():
    t, _ = build([ball(0, 1, "Bat1", runs=4), ball(0, 1, "Bat1", runs=6, inning=3)])
    assert career(t, "Bat1").total_runs == 4


def test_rounding_matches_oracle_round_half_up():
    out = ratio_2dp([113, 1013, 10], [8, 40, 0])
    assert out[0] == 14.13 and out[1] == 25.33 and np.isnan(out[2])   # np.round would give 14.12
