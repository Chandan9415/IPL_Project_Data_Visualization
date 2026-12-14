# Project Demo Video Script (3–4 Minutes)

**Title:** IPL Cricket Player Performance Dashboard – End-to-End Data Analytics (Python, Oracle SQL & Power BI)

---

### [0:00 – 0:30] Introduction & Problem Statement
- **Visual:** Show `README.md` and `documentation/system_architecture.md`.
- **Narration:** *"Hi everyone! Today I'm walking through my end-to-end Sports Analytics project: the **IPL Cricket Player Performance Dashboard**, built with **Python in Google Colab**, **Oracle SQL**, and **Microsoft Power BI**. Raw cricket ball-by-ball logs have over 260,000 deliveries across 17 seasons, team rebrands, and tricky cricket rules like not-out innings, wides vs. no-balls, and run outs. My goal was to build a single, reconciled analytics pipeline where Python, Oracle SQL, and Power BI agree 100%."*

### [0:30 – 1:30] Python Cleaning, EDA & Verification (Google Colab)
- **Visual:** Open `notebooks/IPL_Analysis.ipynb` and `screenshots/eda_01_season_runs_and_scoring_rate.png` & `eda_04_batting_avg_vs_sr.png`.
- **Narration:** *"In Google Colab, I ingested the Kaggle IPL Complete Dataset (`matches.csv` and `deliveries.csv`). Our cleaning pipeline (`python/data_cleaning.py`) standardizes 19 historical franchise names into 15 canonical teams, resolves 51 missing UAE city names deterministically from venue geography without ever fabricating match winners, excludes Super Over deliveries from regular stats, and quarantines any invalid ball records. We also verified 5 benchmark IPL players—including Shikhar Dhawan (6,769 runs), David Warner (6,565 runs), AB de Villiers (5,162 runs), and Virat Kohli's 2024 Orange Cap (741 runs)—matching authoritative cricket records to two decimal places."*

### [1:30 – 2:30] Oracle SQL Star Schema & Analytical Queries
- **Visual:** Show `documentation/ER_diagram.png`, `sql/01_create_tables.sql`, and `sql/03_analysis_queries.sql`.
- **Narration:** *"Next, Python exports a clean Match-Inning-Player Star Schema into Oracle SQL—5 dimensions (`DIM_SEASON`, `DIM_TEAM`, `DIM_VENUE`, `DIM_PLAYER`, `DIM_MATCH`) and 2 fact tables (`FACT_BATTING_INNINGS`, `FACT_BOWLING_INNINGS`). In Oracle SQL, I enforce primary/foreign keys and check constraints, use `NULLIF` so zero-dismissal batters cleanly return `NULL` instead of divide-by-zero errors, and use `RANK()`, `DENSE_RANK()`, and `ROW_NUMBER()` with `PARTITION BY` to handle tied leaderboards—such as Sunil Narine and Ravichandran Ashwin tied at 180 wickets."*

### [2:30 – 3:30] Power BI 5-Page Dashboard Walkthrough
- **Visual:** Walk through Pages 1–5 in Power BI Desktop (`IPL_Dashboard.pbix`).
- **Narration:** *"Finally, Power BI connects to the Oracle warehouse using our canonical DAX library (`dax_measures.dax`). On Page 1, executives see league KPIs and top-10 batters and bowlers. Pages 2 and 3 dive into Batting and Bowling efficiency—averages, strike rates, boundaries, and economy trends. Page 4 enables head-to-head player comparisons using disconnected `Player_A` and `Player_B` slicers. And Page 5 lets users slice by Season and Team to inspect Orange/Purple Cap leaders and drill through to individual player profiles."*

### [3:30 – 3:50] Closing
- **Visual:** Show `documentation/acceptance_testing_report.md` and GitHub repo tree.
- **Narration:** *"All 10 acceptance criteria and Test Cases 1–3 passed with full reconciliation across Python, SQL, and DAX. All code, SQL scripts, DAX measures, and documentation are available in the GitHub repository. Thank you for watching!"*
