"""
IPL Cricket Player Performance Dashboard - Data Cleaning & Star Schema ETL
========================================================================
Transforms raw Kaggle IPL datasets (matches.csv & deliveries.csv) into a
validated, cricket-rule-compliant Star Schema for Oracle SQL and Power BI.

Author: Senior Data Analytics Pipeline
Dataset: Kaggle IPL Complete Dataset (2008-2024) by patrickb1912
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Canonical Mappings (Grounded in IPL Franchise & Venue History 2008-2024)
# ---------------------------------------------------------------------------
TEAM_CANONICAL_MAP: Dict[str, Tuple[str, str]] = {
    "Chennai Super Kings": ("Chennai Super Kings", "CSK"),
    "Deccan Chargers": ("Deccan Chargers", "DCG"),
    "Delhi Daredevils": ("Delhi Capitals", "DC"),
    "Delhi Capitals": ("Delhi Capitals", "DC"),
    "Gujarat Lions": ("Gujarat Lions", "GL"),
    "Gujarat Titans": ("Gujarat Titans", "GT"),
    "Kings XI Punjab": ("Punjab Kings", "PBKS"),
    "Punjab Kings": ("Punjab Kings", "PBKS"),
    "Kochi Tuskers Kerala": ("Kochi Tuskers Kerala", "KTK"),
    "Kolkata Knight Riders": ("Kolkata Knight Riders", "KKR"),
    "Lucknow Super Giants": ("Lucknow Super Giants", "LSG"),
    "Mumbai Indians": ("Mumbai Indians", "MI"),
    "Pune Warriors": ("Pune Warriors India", "PWI"),
    "Rajasthan Royals": ("Rajasthan Royals", "RR"),
    "Rising Pune Supergiant": ("Rising Pune Supergiant", "RPS"),
    "Rising Pune Supergiants": ("Rising Pune Supergiant", "RPS"),
    "Royal Challengers Bangalore": ("Royal Challengers Bengaluru", "RCB"),
    "Royal Challengers Bengaluru": ("Royal Challengers Bengaluru", "RCB"),
    "Sunrisers Hyderabad": ("Sunrisers Hyderabad", "SRH"),
}

VENUE_CANONICAL_MAP: Dict[str, str] = {
    "Arun Jaitley Stadium": "Arun Jaitley Stadium, Delhi",
    "Arun Jaitley Stadium, Delhi": "Arun Jaitley Stadium, Delhi",
    "Feroz Shah Kotla": "Arun Jaitley Stadium, Delhi",
    "Brabourne Stadium": "Brabourne Stadium, Mumbai",
    "Brabourne Stadium, Mumbai": "Brabourne Stadium, Mumbai",
    "Dr DY Patil Sports Academy": "Dr DY Patil Sports Academy, Mumbai",
    "Dr DY Patil Sports Academy, Mumbai": "Dr DY Patil Sports Academy, Mumbai",
    "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium": "ACA-VDCA Cricket Stadium, Visakhapatnam",
    "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium, Visakhapatnam": "ACA-VDCA Cricket Stadium, Visakhapatnam",
    "Eden Gardens": "Eden Gardens, Kolkata",
    "Eden Gardens, Kolkata": "Eden Gardens, Kolkata",
    "Himachal Pradesh Cricket Association Stadium": "HPCA Stadium, Dharamsala",
    "Himachal Pradesh Cricket Association Stadium, Dharamsala": "HPCA Stadium, Dharamsala",
    "M Chinnaswamy Stadium": "M Chinnaswamy Stadium, Bengaluru",
    "M Chinnaswamy Stadium, Bengaluru": "M Chinnaswamy Stadium, Bengaluru",
    "M.Chinnaswamy Stadium": "M Chinnaswamy Stadium, Bengaluru",
    "MA Chidambaram Stadium": "MA Chidambaram Stadium, Chennai",
    "MA Chidambaram Stadium, Chepauk": "MA Chidambaram Stadium, Chennai",
    "MA Chidambaram Stadium, Chepauk, Chennai": "MA Chidambaram Stadium, Chennai",
    "Maharashtra Cricket Association Stadium": "MCA Stadium, Pune",
    "Maharashtra Cricket Association Stadium, Pune": "MCA Stadium, Pune",
    "Subrata Roy Sahara Stadium": "MCA Stadium, Pune",
    "Narendra Modi Stadium, Ahmedabad": "Narendra Modi Stadium, Ahmedabad",
    "Sardar Patel Stadium, Motera": "Narendra Modi Stadium, Ahmedabad",
    "Punjab Cricket Association IS Bindra Stadium": "PCA IS Bindra Stadium, Mohali",
    "Punjab Cricket Association IS Bindra Stadium, Mohali": "PCA IS Bindra Stadium, Mohali",
    "Punjab Cricket Association IS Bindra Stadium, Mohali, Chandigarh": "PCA IS Bindra Stadium, Mohali",
    "Punjab Cricket Association Stadium, Mohali": "PCA IS Bindra Stadium, Mohali",
    "Rajiv Gandhi International Stadium": "Rajiv Gandhi International Stadium, Hyderabad",
    "Rajiv Gandhi International Stadium, Uppal": "Rajiv Gandhi International Stadium, Hyderabad",
    "Rajiv Gandhi International Stadium, Uppal, Hyderabad": "Rajiv Gandhi International Stadium, Hyderabad",
    "Sawai Mansingh Stadium": "Sawai Mansingh Stadium, Jaipur",
    "Sawai Mansingh Stadium, Jaipur": "Sawai Mansingh Stadium, Jaipur",
    "Sheikh Zayed Stadium": "Zayed Cricket Stadium, Abu Dhabi",
    "Zayed Cricket Stadium, Abu Dhabi": "Zayed Cricket Stadium, Abu Dhabi",
    "Wankhede Stadium": "Wankhede Stadium, Mumbai",
    "Wankhede Stadium, Mumbai": "Wankhede Stadium, Mumbai",
}

DETERMINISTIC_CITY_BY_VENUE: Dict[str, str] = {
    "Dubai International Cricket Stadium": "Dubai",
    "Sharjah Cricket Stadium": "Sharjah",
}

BOWLER_DISMISSAL_KINDS = frozenset({
    "bowled",
    "caught",
    "caught and bowled",
    "lbw",
    "stumped",
    "hit wicket",
})

NON_BOWLER_DISMISSAL_KINDS = frozenset({
    "run out",
    "retired hurt",
    "retired out",
    "obstructing the field",
})


def ratio_2dp(numerator, denominator, scale: int = 1) -> np.ndarray:
    """
    ROUND(numerator * scale / denominator, 2) with half-up rounding, NULL when denominator is 0.

    np.round rounds exact halves to even (113/8 = 14.125 -> 14.12) but Oracle ROUND and DAX ROUND
    round them up (14.13). All inputs are whole numbers, so integer maths gives the exact Oracle answer.
    """
    num = np.asarray(numerator, dtype="int64") * scale * 100
    den = np.asarray(denominator, dtype="int64")
    safe_den = np.where(den > 0, den, 1)
    rounded = (2 * num + safe_den) // (2 * safe_den) / 100.0
    return np.where(den > 0, rounded, np.nan)


def load_raw_datasets(raw_dir: str | Path) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Load raw matches.csv and deliveries.csv and normalize legacy column aliases."""
    raw_path = Path(raw_dir)
    matches_path = raw_path / "matches.csv"
    deliveries_path = raw_path / "deliveries.csv"

    if not matches_path.exists() or not deliveries_path.exists():
        raise FileNotFoundError(
            f"Expected matches.csv and deliveries.csv inside {raw_path.resolve()}"
        )

    matches = pd.read_csv(matches_path)
    deliveries = pd.read_csv(deliveries_path)

    # Support legacy Kaggle column names gracefully
    if "batsman" in deliveries.columns and "batter" not in deliveries.columns:
        deliveries = deliveries.rename(columns={"batsman": "batter"})
    if "eliminator" in matches.columns and "super_over" not in matches.columns:
        matches = matches.rename(columns={"eliminator": "super_over"})

    logger.info("Loaded matches=%s, deliveries=%s", matches.shape, deliveries.shape)
    return matches, deliveries


def audit_data_quality(matches: pd.DataFrame, deliveries: pd.DataFrame) -> Dict[str, object]:
    """Run non-destructive data quality checks covering nulls, duplicates, and Test Case 3."""
    valid_ball_mask = (
        deliveries["over"].notna()
        & deliveries["ball"].notna()
        & (pd.to_numeric(deliveries["over"], errors="coerce") >= 0)
        & (pd.to_numeric(deliveries["over"], errors="coerce") <= 19)
        & (pd.to_numeric(deliveries["ball"], errors="coerce") >= 1)
    )
    run_mismatch = (
        deliveries["batsman_runs"].fillna(0) + deliveries["extra_runs"].fillna(0)
        != deliveries["total_runs"].fillna(-1)
    ).sum()

    audit = {
        "matches_rows": int(len(matches)),
        "matches_cols": int(matches.shape[1]),
        "deliveries_rows": int(len(deliveries)),
        "deliveries_cols": int(deliveries.shape[1]),
        "matches_nulls": matches.isnull().sum().to_dict(),
        "deliveries_nulls": deliveries.isnull().sum().to_dict(),
        "exact_dup_matches": int(matches.duplicated().sum()),
        "dup_match_ids": int(matches["id"].duplicated().sum()),
        "exact_dup_deliveries": int(deliveries.duplicated().sum()),
        "dup_delivery_keys": int(
            deliveries.duplicated(
                subset=["match_id", "inning", "over", "ball", "batter", "bowler"]
            ).sum()
        ),
        "orphan_deliveries": int((~deliveries["match_id"].isin(matches["id"])).sum()),
        "invalid_ball_rows": int((~valid_ball_mask).sum()),
        "run_sum_mismatches": int(run_mismatch),
        "super_over_deliveries": int((deliveries["inning"] > 2).sum()),
        "no_result_matches": int((matches["result"] == "no result").sum()),
    }
    return audit


def parse_season_year(season_val: object) -> int:
    """Convert IPL season strings like '2007/08' or '2020/21' to canonical season start/play year."""
    s = str(season_val).strip()
    season_overrides = {
        "2007/08": 2008,
        "2009/10": 2010,
        "2020/21": 2020,
    }
    if s in season_overrides:
        return season_overrides[s]
    return int(s[:4])


def standardize_team_name(name: object) -> object:
    """Map historical franchise names to canonical modern team names while preserving nulls."""
    if pd.isna(name):
        return np.nan
    clean = str(name).strip()
    return TEAM_CANONICAL_MAP.get(clean, (clean, clean[:4].upper()))[0]


def clean_matches(matches: pd.DataFrame) -> pd.DataFrame:
    """Clean and standardize match-level records without fabricating missing outcomes."""
    df = matches.copy()

    # Trim string whitespace across string/object columns
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)

    # Deduplicate on primary key id if any duplicates exist
    df = df.drop_duplicates(subset=["id"], keep="first").copy()

    # Standardize season & date types
    df["season_label"] = df["season"].astype(str)
    df["season_year"] = df["season_label"].apply(parse_season_year).astype(int)
    df["match_date"] = pd.to_datetime(df["date"], errors="raise")

    # Deterministic city backfill strictly from known stadium geography (Dubai/Sharjah)
    missing_city_mask = df["city"].isna() & df["venue"].isin(DETERMINISTIC_CITY_BY_VENUE)
    df.loc[missing_city_mask, "city"] = df.loc[missing_city_mask, "venue"].map(
        DETERMINISTIC_CITY_BY_VENUE
    )

    # Canonicalize team and venue names while keeping raw venue
    for col in ["team1", "team2", "toss_winner", "winner"]:
        df[f"{col}_canonical"] = df[col].apply(standardize_team_name)

    df["venue_raw"] = df["venue"]
    df["venue_canonical"] = df["venue"].map(lambda v: VENUE_CANONICAL_MAP.get(v, v))
    df["is_super_over_match"] = (df["super_over"].astype(str).str.upper() == "Y").astype(int)

    # Ensure numeric types remain nullable Float/Int rather than fabricating zeros
    for num_col in ["result_margin", "target_runs", "target_overs"]:
        if num_col in df.columns:
            df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

    return df


def clean_deliveries(
    deliveries: pd.DataFrame, valid_match_ids: set[int]
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Clean ball-by-ball records and separate any invalid/missing ball rows (Test Case 3).

    Returns
    -------
    (cleaned_valid_deliveries, excluded_anomalous_deliveries)
    """
    df = deliveries.copy()

    for col in ["batting_team", "bowling_team", "batter", "bowler", "non_striker", "player_dismissed", "dismissal_kind", "fielder", "extras_type"]:
        if col in df.columns:
            df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)

    # Remove exact duplicates and orphan match references
    df = df.drop_duplicates().copy()
    df = df[df["match_id"].isin(valid_match_ids)].copy()

    # Validate ball & over integrity (Test Case 3: NEVER coerce missing balls to 0)
    df["over_num"] = pd.to_numeric(df["over"], errors="coerce")
    df["ball_num"] = pd.to_numeric(df["ball"], errors="coerce")
    valid_ball_mask = (
        df["over_num"].notna()
        & df["ball_num"].notna()
        & (df["over_num"] >= 0)
        & (df["over_num"] <= 19)
        & (df["ball_num"] >= 1)
        & df["batsman_runs"].notna()
        & df["total_runs"].notna()
    )

    anomalies = df[~valid_ball_mask].copy()
    valid_df = df[valid_ball_mask].copy()

    valid_df["over"] = valid_df["over_num"].astype(int)
    valid_df["ball"] = valid_df["ball_num"].astype(int)
    valid_df = valid_df.drop(columns=["over_num", "ball_num"])

    # Canonical team names
    valid_df["batting_team_canonical"] = valid_df["batting_team"].apply(standardize_team_name)
    valid_df["bowling_team_canonical"] = valid_df["bowling_team"].apply(standardize_team_name)

    # Cricket statistical flags
    extras_clean = valid_df["extras_type"].astype(object).fillna("none").astype(str).str.lower()
    dismissal_clean = valid_df["dismissal_kind"].astype(object).fillna("none").astype(str).str.lower()

    valid_df["is_super_over"] = (valid_df["inning"] > 2).astype(int)
    valid_df["is_wide"] = (extras_clean == "wides").astype(int)
    valid_df["is_noball"] = (extras_clean == "noballs").astype(int)
    valid_df["is_ball_faced"] = (extras_clean != "wides").astype(int)
    valid_df["is_legal_delivery"] = (~extras_clean.isin(["wides", "noballs"])).astype(int)
    valid_df["is_four"] = (valid_df["batsman_runs"] == 4).astype(int)
    valid_df["is_six"] = (valid_df["batsman_runs"] == 6).astype(int)

    # Bowler runs conceded = bat runs + wides + noballs (excludes byes, legbyes, penalty)
    valid_df["bowler_runs_conceded"] = valid_df["batsman_runs"] + np.where(
        extras_clean.isin(["wides", "noballs"]), valid_df["extra_runs"], 0
    )
    valid_df["is_bowler_wicket"] = (
        (valid_df["is_wicket"] == 1) & dismissal_clean.isin(BOWLER_DISMISSAL_KINDS)
    ).astype(int)
    valid_df["is_batter_dismissed"] = (
        (valid_df["is_wicket"] == 1) & (dismissal_clean != "retired hurt")
    ).astype(int)
    valid_df["is_dot_ball"] = (
        (valid_df["is_legal_delivery"] == 1) & (valid_df["total_runs"] == 0)
    ).astype(int)

    return valid_df, anomalies


def _build_dimensions(
    matches_clean: pd.DataFrame, deliveries_clean: pd.DataFrame
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build conformed Star Schema dimension tables with deterministic surrogate keys."""
    # 1. DIM_SEASON
    dim_season = (
        matches_clean[["season_year", "season_label"]]
        .drop_duplicates()
        .sort_values("season_year")
        .reset_index(drop=True)
    )
    dim_season["season_id"] = np.arange(1, len(dim_season) + 1)
    dim_season = dim_season[["season_id", "season_year", "season_label"]]

    # 2. DIM_TEAM (1 row per canonical franchise)
    canonical_teams = sorted(
        set(matches_clean["team1_canonical"].dropna())
        | set(matches_clean["team2_canonical"].dropna())
    )
    short_lookup = {v[0]: v[1] for v in TEAM_CANONICAL_MAP.values()}
    dim_team = pd.DataFrame(
        {
            "team_id": np.arange(1, len(canonical_teams) + 1),
            "team_name": canonical_teams,
            "team_short_code": [short_lookup.get(t, t[:4].upper()) for t in canonical_teams],
        }
    )

    # 3. DIM_VENUE
    dim_venue = (
        matches_clean[["venue_canonical", "city"]]
        .drop_duplicates(subset=["venue_canonical"])
        .sort_values("venue_canonical")
        .reset_index(drop=True)
    )
    dim_venue["venue_id"] = np.arange(1, len(dim_venue) + 1)
    dim_venue = dim_venue.rename(columns={"venue_canonical": "venue_name"})[
        ["venue_id", "venue_name", "city"]
    ]

    # 4. DIM_PLAYER (union of all batters, bowlers, non-strikers, fielders, POTMs)
    player_series = [
        deliveries_clean["batter"],
        deliveries_clean["bowler"],
        deliveries_clean["non_striker"],
        deliveries_clean["player_dismissed"],
        deliveries_clean["fielder"],
        matches_clean["player_of_match"],
    ]
    all_players = sorted({p for s in player_series for p in s.dropna().unique()})
    batter_set = set(deliveries_clean["batter"].dropna().unique())
    bowler_set = set(deliveries_clean["bowler"].dropna().unique())

    def infer_role(p: str) -> str:
        b, w = p in batter_set, p in bowler_set
        if b and w:
            return "All-Rounder"
        if b:
            return "Batter"
        if w:
            return "Bowler"
        return "Squad/Fielder"

    dim_player = pd.DataFrame(
        {
            "player_id": np.arange(1, len(all_players) + 1),
            "player_name": all_players,
            "primary_role_inferred": [infer_role(p) for p in all_players],
        }
    )

    # 5. DIM_MATCH
    season_map = dict(zip(dim_season["season_year"], dim_season["season_id"]))
    team_map = dict(zip(dim_team["team_name"], dim_team["team_id"]))
    venue_map = dict(zip(dim_venue["venue_name"], dim_venue["venue_id"]))
    player_map = dict(zip(dim_player["player_name"], dim_player["player_id"]))

    dim_match = pd.DataFrame(
        {
            "match_id": matches_clean["id"].astype(int),
            "season_id": matches_clean["season_year"].map(season_map).astype(int),
            "venue_id": matches_clean["venue_canonical"].map(venue_map).astype(int),
            "match_date": matches_clean["match_date"].dt.strftime("%Y-%m-%d"),
            "match_type": matches_clean.get("match_type", "League"),
            "team1_id": matches_clean["team1_canonical"].map(team_map).astype(int),
            "team2_id": matches_clean["team2_canonical"].map(team_map).astype(int),
            "toss_winner_id": matches_clean["toss_winner_canonical"].map(team_map).astype("Int64"),
            "toss_decision": matches_clean["toss_decision"],
            "winner_id": matches_clean["winner_canonical"].map(team_map).astype("Int64"),
            "result": matches_clean["result"],
            "result_margin": matches_clean["result_margin"],
            "player_of_match_id": matches_clean["player_of_match"].map(player_map).astype("Int64"),
            "is_super_over_match": matches_clean["is_super_over_match"],
            "method": matches_clean["method"],
        }
    ).sort_values("match_id").reset_index(drop=True)

    return dim_season, dim_team, dim_venue, dim_player, dim_match


def _build_batting_fact(
    deliveries_clean: pd.DataFrame,
    dim_match: pd.DataFrame,
    dim_team: pd.DataFrame,
    dim_player: pd.DataFrame,
) -> pd.DataFrame:
    """Aggregate ball-by-ball records into match-inning-batter grain FACT_BATTING_INNINGS."""
    reg = deliveries_clean[deliveries_clean["is_super_over"] == 0].copy()
    team_map = dict(zip(dim_team["team_name"], dim_team["team_id"]))
    player_map = dict(zip(dim_player["player_name"], dim_player["player_id"]))
    match_season_map = dict(zip(dim_match["match_id"], dim_match["season_id"]))

    # Identify all (match_id, inning, player) who batted OR stood at non-striker / were dismissed
    striker_appearances = reg[
        ["match_id", "inning", "batter", "batting_team_canonical", "bowling_team_canonical"]
    ].rename(columns={"batter": "player_name"})
    non_striker_appearances = reg[
        ["match_id", "inning", "non_striker", "batting_team_canonical", "bowling_team_canonical"]
    ].rename(columns={"non_striker": "player_name"})

    appearances = pd.concat([striker_appearances, non_striker_appearances], ignore_index=True)
    appearances = appearances.drop_duplicates(
        subset=["match_id", "inning", "player_name"]
    ).copy()

    # Aggregate striker stats
    striker_agg = (
        reg.groupby(["match_id", "inning", "batter"], as_index=False)
        .agg(
            runs_scored=("batsman_runs", "sum"),
            balls_faced=("is_ball_faced", "sum"),
            fours=("is_four", "sum"),
            sixes=("is_six", "sum"),
            dot_balls_faced=("is_dot_ball", "sum"),
        )
        .rename(columns={"batter": "player_name"})
    )

    # Aggregate dismissal info by player_dismissed (handles non-striker run outs accurately!)
    dismissals = reg[reg["is_batter_dismissed"] == 1].copy()
    dismissal_agg = (
        dismissals.groupby(["match_id", "inning", "player_dismissed"], as_index=False)
        .agg(
            dismissals=("is_batter_dismissed", "sum"),
            dismissal_kind=("dismissal_kind", "first"),
            dismissed_by_bowler=("bowler", "first"),
        )
        .rename(columns={"player_dismissed": "player_name"})
    )

    fact = appearances.merge(
        striker_agg, on=["match_id", "inning", "player_name"], how="left"
    ).merge(
        dismissal_agg, on=["match_id", "inning", "player_name"], how="left"
    )

    for col in ["runs_scored", "balls_faced", "fours", "sixes", "dot_balls_faced", "dismissals"]:
        fact[col] = fact[col].fillna(0).astype(int)

    fact["is_dismissed"] = (fact["dismissals"] > 0).astype(int)
    fact["is_not_out"] = (fact["is_dismissed"] == 0).astype(int)
    fact["is_fifty"] = ((fact["runs_scored"] >= 50) & (fact["runs_scored"] < 100)).astype(int)
    fact["is_hundred"] = (fact["runs_scored"] >= 100).astype(int)

    fact["season_id"] = fact["match_id"].map(match_season_map).astype(int)
    fact["player_id"] = fact["player_name"].map(player_map).astype(int)
    fact["team_id"] = fact["batting_team_canonical"].map(team_map).astype(int)
    fact["opponent_team_id"] = fact["bowling_team_canonical"].map(team_map).astype(int)
    fact["bowler_id"] = fact["dismissed_by_bowler"].map(player_map).astype("Int64")

    fact = fact.sort_values(["match_id", "inning", "player_id"]).reset_index(drop=True)
    fact["batting_inning_id"] = np.arange(1, len(fact) + 1)

    return fact[
        [
            "batting_inning_id",
            "match_id",
            "season_id",
            "inning",
            "player_id",
            "team_id",
            "opponent_team_id",
            "runs_scored",
            "balls_faced",
            "fours",
            "sixes",
            "dot_balls_faced",
            "is_dismissed",
            "is_not_out",
            "is_fifty",
            "is_hundred",
            "dismissal_kind",
            "bowler_id",
        ]
    ]


def _build_bowling_fact(
    deliveries_clean: pd.DataFrame,
    dim_match: pd.DataFrame,
    dim_team: pd.DataFrame,
    dim_player: pd.DataFrame,
) -> pd.DataFrame:
    """Aggregate ball-by-ball records into match-inning-bowler grain FACT_BOWLING_INNINGS."""
    reg = deliveries_clean[deliveries_clean["is_super_over"] == 0].copy()
    team_map = dict(zip(dim_team["team_name"], dim_team["team_id"]))
    player_map = dict(zip(dim_player["player_name"], dim_player["player_id"]))
    match_season_map = dict(zip(dim_match["match_id"], dim_match["season_id"]))

    fact = (
        reg.groupby(
            ["match_id", "inning", "bowler", "bowling_team_canonical", "batting_team_canonical"],
            as_index=False,
        )
        .agg(
            legal_balls_bowled=("is_legal_delivery", "sum"),
            runs_conceded=("bowler_runs_conceded", "sum"),
            wickets_taken=("is_bowler_wicket", "sum"),
            dot_balls_bowled=("is_dot_ball", "sum"),
            wides_bowled=("is_wide", "sum"),
            noballs_bowled=("is_noball", "sum"),
            fours_conceded=("is_four", "sum"),
            sixes_conceded=("is_six", "sum"),
        )
        .rename(columns={"bowler": "player_name"})
    )

    fact["season_id"] = fact["match_id"].map(match_season_map).astype(int)
    fact["player_id"] = fact["player_name"].map(player_map).astype(int)
    fact["team_id"] = fact["bowling_team_canonical"].map(team_map).astype(int)
    fact["opponent_team_id"] = fact["batting_team_canonical"].map(team_map).astype(int)
    fact["is_four_wicket_haul"] = ((fact["wickets_taken"] == 4)).astype(int)
    fact["is_five_wicket_haul"] = ((fact["wickets_taken"] >= 5)).astype(int)

    fact = fact.sort_values(["match_id", "inning", "player_id"]).reset_index(drop=True)
    fact["bowling_inning_id"] = np.arange(1, len(fact) + 1)

    return fact[
        [
            "bowling_inning_id",
            "match_id",
            "season_id",
            "inning",
            "player_id",
            "team_id",
            "opponent_team_id",
            "legal_balls_bowled",
            "runs_conceded",
            "wickets_taken",
            "dot_balls_bowled",
            "wides_bowled",
            "noballs_bowled",
            "fours_conceded",
            "sixes_conceded",
            "is_four_wicket_haul",
            "is_five_wicket_haul",
        ]
    ]


def compute_player_batting_summary(
    fact_batting: pd.DataFrame,
    dim_player: pd.DataFrame,
    dim_season: pd.DataFrame | None = None,
    by_season: bool = False,
) -> pd.DataFrame:
    """Compute canonical batting KPIs (safe for 0 dismissals & 0 balls faced)."""
    group_cols = ["player_id"] + (["season_id"] if by_season else [])
    agg = fact_batting.groupby(group_cols, as_index=False).agg(
        matches_batted=("match_id", "nunique"),
        innings=("batting_inning_id", "count"),
        dismissals=("is_dismissed", "sum"),
        not_outs=("is_not_out", "sum"),
        total_runs=("runs_scored", "sum"),
        balls_faced=("balls_faced", "sum"),
        highest_score=("runs_scored", "max"),
        fours=("fours", "sum"),
        sixes=("sixes", "sum"),
        fifties=("is_fifty", "sum"),
        hundreds=("is_hundred", "sum"),
    )

    agg["batting_average"] = ratio_2dp(agg["total_runs"], agg["dismissals"])
    agg["strike_rate"] = ratio_2dp(agg["total_runs"], agg["balls_faced"], scale=100)
    agg["boundary_pct"] = ratio_2dp(agg["fours"] * 4 + agg["sixes"] * 6, agg["total_runs"], scale=100)

    agg = agg.merge(dim_player[["player_id", "player_name"]], on="player_id", how="left")
    if by_season and dim_season is not None:
        agg = agg.merge(dim_season[["season_id", "season_year"]], on="season_id", how="left")
        agg["season_rank_dense"] = (
            agg.groupby("season_year")["total_runs"]
            .rank(method="dense", ascending=False)
            .astype(int)
        )
        agg["season_rank_comp"] = (
            agg.groupby("season_year")["total_runs"]
            .rank(method="min", ascending=False)
            .astype(int)
        )
    else:
        agg["career_rank_dense"] = agg["total_runs"].rank(method="dense", ascending=False).astype(int)
        agg["career_rank_comp"] = agg["total_runs"].rank(method="min", ascending=False).astype(int)

    return agg.sort_values(["total_runs", "strike_rate"], ascending=[False, False]).reset_index(drop=True)


def compute_player_bowling_summary(
    fact_bowling: pd.DataFrame,
    dim_player: pd.DataFrame,
    dim_season: pd.DataFrame | None = None,
    by_season: bool = False,
) -> pd.DataFrame:
    """Compute canonical bowling KPIs (safe for 0 wickets & 0 legal deliveries)."""
    group_cols = ["player_id"] + (["season_id"] if by_season else [])
    agg = fact_bowling.groupby(group_cols, as_index=False).agg(
        innings_bowled=("bowling_inning_id", "count"),
        legal_balls=("legal_balls_bowled", "sum"),
        runs_conceded=("runs_conceded", "sum"),
        total_wickets=("wickets_taken", "sum"),
        dot_balls=("dot_balls_bowled", "sum"),
        wides=("wides_bowled", "sum"),
        noballs=("noballs_bowled", "sum"),
        four_wickets=("is_four_wicket_haul", "sum"),
        five_wickets=("is_five_wicket_haul", "sum"),
    )

    agg["overs_bowled"] = (agg["legal_balls"] // 6) + (agg["legal_balls"] % 6) / 10.0
    agg["economy_rate"] = ratio_2dp(agg["runs_conceded"], agg["legal_balls"], scale=6)
    agg["bowling_average"] = ratio_2dp(agg["runs_conceded"], agg["total_wickets"])
    agg["bowling_strike_rate"] = ratio_2dp(agg["legal_balls"], agg["total_wickets"])
    agg["dot_ball_pct"] = ratio_2dp(agg["dot_balls"], agg["legal_balls"], scale=100)

    agg = agg.merge(dim_player[["player_id", "player_name"]], on="player_id", how="left")
    if by_season and dim_season is not None:
        agg = agg.merge(dim_season[["season_id", "season_year"]], on="season_id", how="left")
        agg["season_rank_dense"] = (
            agg.groupby("season_year")["total_wickets"]
            .rank(method="dense", ascending=False)
            .astype(int)
        )
    else:
        agg["career_rank_dense"] = agg["total_wickets"].rank(method="dense", ascending=False).astype(int)

    return agg.sort_values(["total_wickets", "economy_rate"], ascending=[False, True]).reset_index(drop=True)


def build_star_schema(
    matches_clean: pd.DataFrame, deliveries_clean: pd.DataFrame
) -> Dict[str, pd.DataFrame]:
    """Assemble full Star Schema tables and precomputed summary tables."""
    dim_season, dim_team, dim_venue, dim_player, dim_match = _build_dimensions(
        matches_clean, deliveries_clean
    )
    fact_batting = _build_batting_fact(deliveries_clean, dim_match, dim_team, dim_player)
    fact_bowling = _build_bowling_fact(deliveries_clean, dim_match, dim_team, dim_player)

    career_bat = compute_player_batting_summary(fact_batting, dim_player, by_season=False)
    season_bat = compute_player_batting_summary(fact_batting, dim_player, dim_season, by_season=True)
    career_bowl = compute_player_bowling_summary(fact_bowling, dim_player, by_season=False)
    season_bowl = compute_player_bowling_summary(fact_bowling, dim_player, dim_season, by_season=True)

    return {
        "dim_season": dim_season,
        "dim_team": dim_team,
        "dim_venue": dim_venue,
        "dim_player": dim_player,
        "dim_match": dim_match,
        "fact_batting_innings": fact_batting,
        "fact_bowling_innings": fact_bowling,
        "summary_career_batting": career_bat,
        "summary_season_batting": season_bat,
        "summary_career_bowling": career_bowl,
        "summary_season_bowling": season_bowl,
    }


def export_star_schema(tables: Dict[str, pd.DataFrame], output_dir: str | Path) -> None:
    """Export all cleaned Star Schema and summary tables to UTF-8 CSV files."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        target = out_path / f"{name}.csv"
        df.to_csv(target, index=False, encoding="utf-8")
        logger.info("Exported %-26s -> %s (%d rows)", name, target, len(df))


def run_pipeline(
    raw_dir: str | Path, processed_dir: str | Path
) -> Tuple[Dict[str, object], Dict[str, pd.DataFrame], pd.DataFrame]:
    """Execute end-to-end ingestion, DQ audit, cleaning, Star Schema build, and CSV export."""
    matches_raw, deliveries_raw = load_raw_datasets(raw_dir)
    audit = audit_data_quality(matches_raw, deliveries_raw)

    matches_clean = clean_matches(matches_raw)
    deliveries_clean, ball_anomalies = clean_deliveries(
        deliveries_raw, set(matches_clean["id"].astype(int))
    )
    audit["excluded_anomalous_deliveries"] = int(len(ball_anomalies))

    tables = build_star_schema(matches_clean, deliveries_clean)
    export_star_schema(tables, processed_dir)
    return audit, tables, ball_anomalies


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    raw_directory = project_root / "data" / "raw"
    processed_directory = project_root / "data" / "processed"
    audit_report, star_tables, anomalies_df = run_pipeline(raw_directory, processed_directory)
    print("PIPELINE COMPLETE. Audit summary:", audit_report)
