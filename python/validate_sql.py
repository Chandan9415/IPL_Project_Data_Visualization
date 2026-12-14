"""
Run the Oracle SQL files in DuckDB on the processed CSVs and check that SQL gives the
same numbers as Python (data_cleaning.py), player by player.

Only two Oracle-only bits are swapped before running:
    FETCH FIRST n ROWS ONLY  ->  LIMIT n
    (01/02 are Oracle DDL / external-table loads, so tables are created straight from the CSVs here)

Writes documentation/results/sql_vs_python.csv and documentation/results/benchmark_players.csv.
Usage:
    python python/validate_sql.py
"""
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "documentation" / "results"
TABLES = ["dim_season", "dim_team", "dim_venue", "dim_player", "dim_match",
          "fact_batting_innings", "fact_bowling_innings"]
BENCHMARK = ["S Dhawan", "DA Warner", "AB de Villiers", "V Kohli", "MS Dhoni"]


def sql_statements(path):
    text = re.sub(r"--[^\n]*", "", path.read_text(encoding="utf-8"))
    text = re.sub(r"FETCH FIRST (\d+) ROWS ONLY", r"LIMIT \1", text)
    return [s.strip() for s in text.split(";") if s.strip()]


# ratio columns: (numerator, denominator, scale) using the Python CSV's whole-number columns
RATIOS = {
    "batting_average": (lambda r: r.total_runs, lambda r: r.dismissals, 1),
    "strike_rate": (lambda r: r.total_runs, lambda r: r.balls_faced, 100),
    "boundary_pct": (lambda r: r.fours * 4 + r.sixes * 6, lambda r: r.total_runs, 100),
    "economy_rate": (lambda r: r.runs_conceded, lambda r: r.legal_balls, 6),
    "bowling_average": (lambda r: r.runs_conceded, lambda r: r.total_wickets, 1),
    "bowling_strike_rate": (lambda r: r.legal_balls, lambda r: r.total_wickets, 1),
    "dot_ball_pct": (lambda r: r.dot_balls, lambda r: r.legal_balls, 100),
}


def exact_oracle_round(num, den, scale):
    """What Oracle's exact NUMBER maths gives for ROUND(num * scale / den, 2)."""
    return float((Decimal(int(num)) * scale / Decimal(int(den))).quantize(Decimal("0.01"), ROUND_HALF_UP))


def compare(con, view, csv_name, keys, cols):
    """Join the SQL view to the Python CSV on keys and count values that differ.

    DuckDB divides in floating point, so a value that is exactly x.xx5 (e.g. 1013/40 = 25.325) can come out
    as 25.32499.. and round down, while Oracle (exact decimals) gives 25.33. When SQL and Python differ, the
    exact Oracle answer is recomputed with Decimal: if Python equals it, the difference is a DuckDB float
    artifact and is reported separately, not hidden.
    """
    sql = con.execute(f"SELECT * FROM {view}").df()
    py = pd.read_csv(PROCESSED / f"{csv_name}.csv")
    m = py.merge(sql, on=keys, how="outer", suffixes=("_py", "_sql"), indicator=True)
    assert (m["_merge"] == "both").all(), f"{view}: rows missing on one side"
    py_cols = m.rename(columns=lambda c: c[:-3] if c.endswith("_py") else c)   # Python-side names
    bad = artifacts = 0
    for c in cols:
        a, b = m[f"{c}_py"], m[f"{c}_sql"]
        # both NULL is a match (e.g. batting average of a never-dismissed batter)
        diff = ~((a.isna() & b.isna()) | ((a - b).abs() < 1e-9))
        for i in m.index[diff]:
            num_f, den_f, scale = RATIOS.get(c, (None, None, None))
            row = py_cols.loc[i]
            if num_f and abs(exact_oracle_round(num_f(row), den_f(row), scale) - a[i]) < 1e-9:
                artifacts += 1
            else:
                bad += 1
                print(f"  {view}.{c} differs:", m.loc[i, keys + [f'{c}_py', f'{c}_sql']].to_dict())
    return {"check": f"{view} vs {csv_name}.csv", "rows": len(m), "columns_compared": len(cols),
            "real_mismatches": bad, "duckdb_float_rounding_only": artifacts,
            "match": "yes" if bad == 0 else "NO"}


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    for t in TABLES:
        con.execute(f"CREATE TABLE {t.upper()} AS SELECT * FROM read_csv_auto('{(PROCESSED / f'{t}.csv').as_posix()}')")

    for stmt in sql_statements(ROOT / "sql" / "04_create_views.sql"):
        con.execute(stmt)
    q = sql_statements(ROOT / "sql" / "03_analysis_queries.sql")
    for stmt in q:
        con.execute(stmt).fetchall()
    print(f"Ran {len(q)} queries from 03_analysis_queries.sql and all 6 views from 04_create_views.sql")

    bat_cols = ["innings", "dismissals", "not_outs", "total_runs", "balls_faced", "highest_score",
                "fours", "sixes", "fifties", "hundreds", "batting_average", "strike_rate"]
    bowl_cols = ["innings_bowled", "runs_conceded", "total_wickets", "economy_rate", "bowling_average",
                 "bowling_strike_rate"]
    checks = [
        compare(con, "VW_CAREER_BATTING_KPI", "summary_career_batting", ["player_id"],
                bat_cols + ["boundary_pct"]),
        compare(con, "VW_SEASON_BATTING_KPI", "summary_season_batting", ["player_id", "season_year"], bat_cols),
        compare(con, "VW_CAREER_BOWLING_KPI", "summary_career_bowling", ["player_id"], bowl_cols + ["dot_ball_pct"]),
        compare(con, "VW_SEASON_BOWLING_KPI", "summary_season_bowling", ["player_id", "season_year"], bowl_cols),
    ]
    # ranks: SQL RANK/DENSE_RANK vs pandas rank(method="min"/"dense")
    r = con.execute("SELECT player_id, runs_comp_rank, runs_dense_rank FROM VW_CAREER_BATTING_KPI").df()
    py = pd.read_csv(PROCESSED / "summary_career_batting.csv").merge(r, on="player_id")
    rank_bad = int(((py.career_rank_comp != py.runs_comp_rank) | (py.career_rank_dense != py.runs_dense_rank)).sum())
    checks.append({"check": "Career runs RANK / DENSE_RANK (SQL vs pandas)", "rows": len(py), "columns_compared": 2,
                   "real_mismatches": rank_bad, "duckdb_float_rounding_only": 0, "match": "yes" if rank_bad == 0 else "NO"})

    out = pd.DataFrame(checks)
    out.to_csv(RESULTS / "sql_vs_python.csv", index=False)
    print(out.to_string(index=False))

    # the 5 benchmark batters (career) straight from the SQL view
    bench = con.execute(
        "SELECT player_name, innings, not_outs, dismissals, total_runs, balls_faced, batting_average, strike_rate, "
        "highest_score, hundreds, fifties FROM VW_CAREER_BATTING_KPI WHERE player_name IN "
        f"({', '.join(repr(p) for p in BENCHMARK)}) ORDER BY total_runs DESC").df()
    bench.to_csv(RESULTS / "benchmark_players.csv", index=False)
    print(bench.to_string(index=False))

    ties = con.execute("SELECT player_name, total_wickets, wickets_comp_rank, wickets_dense_rank "
                       "FROM VW_CAREER_BOWLING_KPI WHERE wickets_dense_rank BETWEEN 4 AND 6 "
                       "ORDER BY total_wickets DESC, player_name").df()
    ties.to_csv(RESULTS / "tied_bowlers_rank.csv", index=False)
    print(ties.to_string(index=False))

    assert (out["match"] == "yes").all(), "SQL and Python disagree"
    print("All SQL checks passed.")


if __name__ == "__main__":
    main()
