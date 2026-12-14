# Acceptance Testing & Cross-Layer Reconciliation Report

**Project:** IPL Cricket Player Performance Dashboard  
**What was run:** Python ETL (`python/data_cleaning.py`), the notebook (`notebooks/IPL_Analysis.ipynb`),
10 automated tests (`tests/test_cleaning.py`, pytest), and the Oracle SQL views and queries
(`sql/04_create_views.sql`, `sql/03_analysis_queries.sql`) executed in DuckDB by `python/validate_sql.py`.

> **Environment note:** The SQL views and queries were executed for real (in DuckDB) on the full
> 1,095-match / 260,920-delivery dataset, and compared value by value with the Python output.
> `01_create_tables.sql` / `02_load_data.sql` are Oracle-only (DDL, external tables) and still need one run in
> Oracle 21c XE. The Power BI `.pbix` has to be built by hand in Power BI Desktop (guide in `powerbi/`).

---

## 1. Measurable Acceptance Criteria Results

| # | Acceptance Criterion | Expected Result | Actual Observed Result | Status |
| :---: | :--- | :--- | :--- | :---: |
| **1** | Runs calculated for 5 sample players | Exact match to official IPL totals (`S Dhawan: 6,769`, `DA Warner: 6,565`, `AB de Villiers: 5,162`, `V Kohli 2024: 741`, `MS Dhoni 2024: 161`) | `6,769`, `6,565`, `5,162`, `741`, `161` (bonus `RG Sharma 2024: 417`) | **PASS** |
| **2** | Batting averages for 5 sample players | `Runs / Dismissals`, not-outs excluded (`35.26`, `40.52`, `39.71`, `61.75`, `53.67`) | `35.26`, `40.52`, `39.71`, `61.75`, `53.67` | **PASS** |
| **3** | Strike rates for 5 sample players | `(Runs / Balls faced excl. wides) x 100` (`127.14`, `139.77`, `151.69`, `154.70`, `220.55`) | `127.14`, `139.77`, `151.69`, `154.70`, `220.55` | **PASS** |
| **4** | External verification | Same scope as official records | See [`verification_report.md`](verification_report.md) | **PASS** |
| **5** | Season top performers | Orange / Purple Cap leader for all 17 seasons | e.g. `2016 V Kohli 973`, `2023 Shubman Gill 890`, `2024 V Kohli 741`; `2024 HV Patel 24 wkts` | **PASS** |
| **6** | Player comparison | Per-player metrics without cross-contamination | SQL Query 8 (`WHERE player_name IN (...)`) and DAX `Player_A` / `Player_B` selectors | **PASS** |
| **7** | **Test Case 1:** Not-out innings | Dismissals exclude not-outs; 0-dismissal batters get `NULL`, not `0` | `MS Dhoni` career 95 not-outs, avg `39.13`; 2024 8 not-outs, avg `53.67`. pytest: `test_not_out_batter_has_no_average_not_zero`, `test_average_divides_by_dismissals_not_innings` | **PASS** |
| **8** | **Test Case 2:** Tied rankings | `RANK()` skips (`5, 5, 7`), `DENSE_RANK()` does not (`5, 5, 6`) | Live data: `SP Narine` and `R Ashwin` both `180` wkts -> rank 5/5, then `A Mishra` `174` -> RANK 7, DENSE_RANK 6 (`documentation/results/tied_bowlers_rank.csv`). pytest: `test_tied_runs_share_rank_and_dense_rank_has_no_gap` | **PASS** |
| **9** | **Test Case 3:** Missing balls | Invalid / missing `ball` or `over` rows quarantined, never treated as 0 | Live dataset: `0` invalid rows. pytest `test_missing_or_invalid_balls_are_quarantined_not_zero_filled`: a `NaN` ball and an `over = -1` row are both quarantined and do not count as balls faced | **PASS** |
| **10** | Cross-layer reconciliation | Python CSVs = SQL views | `python/validate_sql.py`: every value of the 4 KPI views (5,800 player rows) and the RANK / DENSE_RANK columns matches Python (`documentation/results/sql_vs_python.csv`) | **PASS** |

---

## 2. Bug found and fixed during testing: rounding of exact halves

The first SQL-vs-Python run did **not** match: 134 values were 0.01 apart. The cause was `np.round`, which rounds
an exact half to the nearest even number (`113 / 8 = 14.125 -> 14.12`), while Oracle `ROUND` and DAX `ROUND`
round halves up (`14.13`). The Python now uses `ratio_2dp()`, which rounds half up with whole-number maths, so
it gives Oracle's exact answer. None of the benchmark numbers in this report changed; the affected values were
other players' (e.g. SP Narine's economy in one season `7.12 -> 7.13`).

DuckDB itself divides in floating point, so 3 career batting averages that are exactly `x.xx5`
(e.g. `1013 / 40 = 25.325`) come out of DuckDB as `25.32` while Oracle and Python give `25.33`. The validation
script recomputes those cases with exact decimals and reports them separately (column
`duckdb_float_rounding_only`), instead of hiding them behind a tolerance.

---

## 3. Automated tests (`python -m pytest -q` -> 10 passed)

| Test | What it proves |
|---|---|
| `test_not_out_batter_has_no_average_not_zero` | Never-dismissed batter gets `NULL` average (Test Case 1) |
| `test_average_divides_by_dismissals_not_innings` | 161 runs, 11 innings, 3 dismissals -> `53.67` |
| `test_non_striker_run_out_counts_for_non_striker` | Run-out is charged to the player dismissed, not the striker, and is not a bowler wicket |
| `test_retired_hurt_is_not_a_dismissal` | Retired hurt keeps the batter not out |
| `test_tied_runs_share_rank_and_dense_rank_has_no_gap` | `1, 2, 2, 4` vs `1, 2, 2, 3` (Test Case 2) |
| `test_missing_or_invalid_balls_are_quarantined_not_zero_filled` | Test Case 3 |
| `test_wides_not_balls_faced_but_no_balls_are` | Strike-rate denominator and bowler legal balls |
| `test_byes_and_legbyes_not_charged_to_bowler` | Economy uses bowler runs only |
| `test_super_over_balls_excluded_from_stats` | Super Over runs are not in career totals |
| `test_rounding_matches_oracle_round_half_up` | `14.125 -> 14.13`, `25.325 -> 25.33`, denominator 0 -> `NULL` |
