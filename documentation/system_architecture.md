# System Architecture & 10-Phase Delivery Roadmap

## 1. End-to-End Architecture Overview

The **IPL Cricket Player Performance Dashboard** follows a modern 4-layer analytics warehouse architecture:

1. **Ingestion & Transformation Layer (Python in Google Colab):** Reads raw Kaggle `matches.csv` and `deliveries.csv`, performs schema validation, missing-value auditing, duplicate detection, entity standardization (teams/seasons/players), cricket-rule feature engineering, EDA, and exports clean Star Schema CSV files.
2. **Relational Warehouse Layer (Oracle SQL):** Loads the cleaned Star Schema (`DIM_SEASON`, `DIM_TEAM`, `DIM_PLAYER`, `DIM_VENUE`, `DIM_MATCH`, `FACT_BATTING_INNINGS`, `FACT_BOWLING_INNINGS`) with primary/foreign keys, check constraints, tie-aware analytical queries (`RANK`, `DENSE_RANK`, `ROW_NUMBER`), and BI-ready SQL views.
3. **Semantic & Visualization Layer (Microsoft Power BI):** Connects to Oracle Database (or the identically structured processed Star Schema CSVs if working offline), implements canonical DAX measures (`DIVIDE`, `RANKX`), and renders a 5-page interactive dashboard with slicers, drill-down, and drill-through.
4. **Governance & Documentation Layer (GitHub):** Houses reproducible code, data-quality reports, external verification reports, acceptance test logs, and presentation assets.

```mermaid
flowchart LR
    A["Kaggle Dataset<br/>matches.csv & deliveries.csv<br/>(Cricsheet 2008–2024)"] --> B["Google Colab (Python)<br/>Pandas, NumPy, Matplotlib, Seaborn<br/>Cleaning, Feature Eng, EDA, Tests"]
    B --> C["Curated Star Schema CSVs<br/>data/processed/*.csv"]
    B --> D["DQ & 5-Player Verification<br/>documentation/*.md"]
    C --> E["Oracle Database (Oracle SQL)<br/>DDL, Constraints, Joins,<br/>Analytical Views"]
    E --> F["Microsoft Power BI Desktop<br/>DAX Measures, 5 Dashboard Pages,<br/>Slicers & Drill-Through"]
    F --> G["GitHub Repository<br/>Code, Docs, PBIX, Demo"]
```

---

## 2. Target Star Schema Preview (Detailed in Phase 6)

To keep Power BI responsive and ensure Python, Oracle SQL, and DAX calculate identical career/season metrics without many-to-many ambiguity, our curated warehouse uses **match-inning player grain** fact tables alongside conformed dimensions:

- **Dimension Tables:**
  - `DIM_SEASON` (`season_id`, `season_year`, `season_label`)
  - `DIM_TEAM` (`team_id`, `team_name`, `team_short_code`)
  - `DIM_PLAYER` (`player_id`, `player_name`, `primary_role_inferred`)
  - `DIM_VENUE` (`venue_id`, `venue_name`, `city`)
  - `DIM_MATCH` (`match_id`, `season_id`, `venue_id`, `match_date`, `match_type`, `team1_id`, `team2_id`, `toss_winner_id`, `toss_decision`, `winner_id`, `result`, `result_margin`, `player_of_match_id`, `is_super_over_match`, `method`)
- **Fact Tables:**
  - `FACT_BATTING_INNINGS` — 1 row per `(match_id, inning, batter_id)` with `team_id`, `opponent_team_id`, `runs_scored`, `balls_faced`, `fours`, `sixes`, `dot_balls_faced`, `is_dismissed`, `is_not_out`, `is_fifty`, `is_hundred`, `dismissal_kind`, `bowler_id` (Super Over balls are excluded).
  - `FACT_BOWLING_INNINGS` — 1 row per `(match_id, inning, bowler_id)` with `team_id`, `opponent_team_id`, `legal_balls_bowled`, `runs_conceded`, `wickets_taken`, `dot_balls_bowled`, `wides_bowled`, `noballs_bowled`, `fours_conceded`, `sixes_conceded`, `is_four_wicket_haul`, `is_five_wicket_haul` (Super Over balls are excluded).

> **Why Inning-Player Grain?** Summing `runs_scored` and `is_dismissed` over `FACT_BATTING_INNINGS` works seamlessly at match, season, opponent, venue, and career levels in both Oracle SQL and Power BI DAX—without scanning 250,000+ raw ball rows for every slicer click—while preserving exact `Highest Score`, `50s`, `100s`, and `Not-Out` counts!

---

## 3. 10-Phase Execution Plan

| Phase | Title | Primary Deliverables | Status |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Project Planning & Dataset Selection | Repo structure, `problem_statement.md`, `KPI_definitions.md`, `system_architecture.md`, `README.md` | Complete |
| **Phase 2** | Kaggle Download & Google Colab Setup | Colab setup guide, Kaggle API ingestion notebook section, initial schema inspection | Complete |
| **Phase 3** | Python Data Cleaning & Preprocessing | `IPL_Analysis.ipynb` (cleaning modules), `data_cleaning.py`, `data_quality_report.md` | Complete |
| **Phase 4** | Feature Engineering & EDA | Player/season/bowling aggregations, Matplotlib/Seaborn EDA charts, Star Schema CSV exports | Complete |
| **Phase 5** | Statistical Validation (5 IPL Players) | Cross-check 5 IPL stars vs. official IPL/ESPNcricinfo stats, `verification_report.md` | Complete |
| **Phase 6** | Oracle SQL Database Design & Load | `ER_diagram.png`, `01_create_tables.sql`, `02_load_data.sql`, load validation | Complete (DDL written; run once in Oracle 21c XE) |
| **Phase 7** | SQL Analytical Queries & Views | `03_analysis_queries.sql`, `04_create_views.sql` (`RANK`, `DENSE_RANK`, `ROW_NUMBER`) | Complete (validated in DuckDB vs Python) |
| **Phase 8** | Power BI Dashboard Development | Oracle-to-Power BI connection guide, DAX measures, 5-page dashboard & `.pbix` build guide | Guide + DAX complete; `.pbix` to be built in Power BI Desktop |
| **Phase 9** | Testing & Acceptance Criteria | Test Cases 1–3 + full reconciliation report across Python, SQL, and Power BI | Complete (10 pytest cases + SQL reconciliation) |
| **Phase 10** | Documentation, GitHub & Presentation | `insights.md`, finalized `README.md`, demo video script, GitHub push checklist | Complete |

---

## 4. Measurable Acceptance Criteria Summary

1. Exact run totals verified for 5 sample IPL players.
2. Exact batting averages (excluding not-out innings from dismissals) verified for 5 sample players.
3. Exact strike rates (excluding wides from balls faced) verified for 5 sample players.
4. All 5 sample players reconciled against authoritative cricket sources with matching scope documented.
5. Top-performing batters and bowlers accurately ranked for each IPL season.
6. Head-to-head player comparison works across career and season slicers.
7. Test Case 1 (Not-out innings & zero-dismissal null safety) passes across Python, SQL, and DAX.
8. Test Case 2 (Tied rankings: `RANK()` vs `DENSE_RANK()`) passes across Python, SQL, and DAX.
9. Test Case 3 (Missing balls audit without zero-imputation) passes and is documented.
10. Python, Oracle SQL, and Power BI KPIs reconcile 100%.
