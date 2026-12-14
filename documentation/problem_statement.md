# Project Problem Statement & Dataset Specification

**Project Title:** IPL Cricket Player Performance Dashboard – End-to-End Data Analytics Using Python, Oracle SQL, and Power BI  
**Domain:** Sports & Entertainment Analytics  
**Authoring Scope:** Phase 1 (Planning & Architecture)

---

## 1. Business Context & Problem Statement

The **Indian Premier League (IPL)** is the world's premier franchise T20 cricket league, generating hundreds of thousands of ball-by-ball event records across seasons since 2008. Franchise team analysts, coaches, auction scouts, broadcasters, and fans regularly evaluate players on consistency, scoring tempo, wicket-taking ability, and season-over-season durability.

However, raw ball-by-ball match logs present several analytical challenges:

1. **Fragmented Granularity:** Raw cricket feeds are recorded per delivery (hundreds of thousands of rows) alongside separate match-level metadata. Calculating player career or season statistics accurately requires applying strict cricket scoring rules (for example, excluding wides from balls faced, excluding run outs from bowler wickets, and separating not-out innings from dismissals).
2. **Inconsistent Historical Entities:** Over 17 IPL seasons (2008–2024), franchises have rebranded (e.g., *Delhi Daredevils* → *Delhi Capitals*, *Kings XI Punjab* → *Punjab Kings*, *Royal Challengers Bangalore* → *Royal Challengers Bengaluru*, *Rising Pune Supergiants* vs. *Rising Pune Supergiant*), venues have changed names, and season labels vary (`2007/08`, `2009/10`, `2020/21`).
3. **Metric Discrepancies Across Tools:** Ad-hoc spreadsheets often produce conflicting batting averages, strike rates, or economy rates because Python scripts, SQL queries, and BI dashboards implement different denominator or tie-breaking rules.
4. **Lack of Self-Service Comparison & Drill-Down:** Stakeholders need a unified, interactive analytical layer where they can compare two or more players side by side, inspect season leaders, and drill from league totals down to individual matches without manually querying raw CSVs.

### Problem Statement
> Design and implement a reproducible, end-to-end sports analytics pipeline that ingests raw Kaggle IPL ball-by-ball and match data into **Python (Google Colab)** for cleaning, validation, and Star Schema modeling; persists the curated data into an **Oracle SQL** relational warehouse with tie-aware analytical views; and delivers a 5-page interactive **Microsoft Power BI** dashboard with verified KPI consistency across all three layers.

---

## 2. Project Objectives & Key Analytical Questions

The completed solution enables users to answer:

- **Batting Performance:** Who are the all-time and season-wise leaders in total runs, boundaries (4s/6s), batting average, and strike rate? How do not-out innings affect batting averages?
- **Bowling Performance:** Which bowlers lead in wickets, economy rate, bowling average, and bowling strike rate? How are team-only dismissals (e.g., run outs) properly excluded?
- **Season & Team Trends:** How have scoring rates, boundary frequencies, and top performers (Orange Cap / Purple Cap contenders) evolved across IPL seasons?
- **Head-to-Head Player Comparison:** How do two or more selected players compare across career totals, efficiency KPIs, and season-by-season trajectories?
- **Data Reliability:** Do our calculated player statistics reconcile 100% across Python, Oracle SQL, and Power BI—and match authoritative IPL/ESPNcricinfo records for selected benchmark players?

---

## 3. Selected Kaggle Dataset

### 3.1 Dataset Identification
- **Dataset Title:** **IPL Complete Dataset (2008–2024)** *(originally titled IPL Complete Dataset (2008-2020) and continuously updated by the maintainer)*
- **Maintainer / Publisher:** Prateek Bhardwaj (`patrickb1912`) on Kaggle
- **Primary Upstream Data Source:** [Cricsheet](https://cricsheet.org/) open ball-by-ball cricket match logs
- **Original Kaggle Source Link:** [https://www.kaggle.com/datasets/patrickb1912/ipl-complete-dataset-20082020](https://www.kaggle.com/datasets/patrickb1912/ipl-complete-dataset-20082020)

### 3.2 Why This Dataset Was Selected
1. **Dual-Level Granularity:** Contains both `matches.csv` (match-level metadata) and `deliveries.csv` (ball-by-ball events), directly satisfying every required analytical attribute.
2. **Cricket-Accurate Extras & Dismissals:** Explicitly separates `batsman_runs`, `extra_runs`, `total_runs`, `extras_type` (`wides`, `noballs`, `byes`, `legbyes`, `penalty`), `is_wicket`, `player_dismissed`, `dismissal_kind`, and `fielder`—essential for computing legal balls faced, legal deliveries bowled, and bowler-credited wickets without guesswork.
3. **Multi-Season Longevity:** Covers IPL seasons from 2008 onward (updated through IPL 2024 in the active Kaggle release), enabling long-term trend analysis and authoritative external verification.

### 3.3 Dataset Structure & Column Dictionary

#### File 1: `matches.csv` (Match-Level Summary — 1 row per match)
| Column Name | Expected Data Type | Description |
| :--- | :--- | :--- |
| `id` | Integer (PK) | Unique match identifier |
| `season` | String / Year | IPL season identifier (e.g., `2007/08`, `2009`, `2020/21`, `2024`) |
| `city` | String | Host city (contains known nulls for some UAE matches such as Sharjah/Dubai 2014) |
| `date` | Date (`YYYY-MM-DD`) | Match date |
| `match_type` | String | *(In 2008–2024 updates)* Stage of tournament (e.g., `League`, `Qualifier 1`, `Final`) |
| `player_of_match` | String | Player awarded Player of the Match (nullable for abandoned/no-result matches) |
| `venue` | String | Stadium / ground name |
| `team1` | String | First participating team |
| `team2` | String | Second participating team |
| `toss_winner` | String | Team that won the coin toss |
| `toss_decision` | String | Choice made by toss winner (`bat` or `field`) |
| `winner` | String | Winning team (nullable for `no result` matches) |
| `result` | String | Outcome type (`runs`, `wickets`, `tie`, `no result`) |
| `result_margin` | Numeric (Nullable) | Winning margin in runs or wickets (`NULL` for ties / no results) |
| `target_runs` | Numeric (Nullable) | *(In 2008–2024 updates)* Target set for second innings |
| `target_overs` | Numeric (Nullable) | *(In 2008–2024 updates)* Allocated overs for second innings |
| `super_over` | String (`Y`/`N`) | Indicator for Super Over tie-breaker (named `eliminator` in some earlier releases) |
| `method` | String (Nullable) | Duckworth–Lewis (`D/L`) indicator if applied |
| `umpire1`, `umpire2` | String | Names of on-field umpires |

> **Schema Note:** Earlier revisions of this dataset included `neutral_venue` and `eliminator` instead of `match_type`, `target_runs`, `target_overs`, and `super_over`. Our Phase 3 Python ingestion script will inspect actual downloaded columns dynamically and log the exact schema observed in Phase 2.

#### File 2: `deliveries.csv` (Ball-by-Ball Events — 1 row per delivery)
| Column Name | Expected Data Type | Description |
| :--- | :--- | :--- |
| `match_id` | Integer (FK) | Foreign key referencing `matches.csv` (`id`) |
| `inning` | Integer | Inning number (`1`, `2`, and `3`/`4`/`5`/`6` for Super Overs) |
| `batting_team` | String | Name of batting team on this delivery |
| `bowling_team` | String | Name of bowling/fielding team on this delivery |
| `over` | Integer | Over number (`0` to `19`, 0-indexed in Cricsheet/Kaggle format) |
| `ball` | Integer | Delivery sequence number within the over (`1`, `2`, `3`, ..., including extras) |
| `batter` | String | Striker facing the delivery (historically `batsman` in older Kaggle versions) |
| `bowler` | String | Bowler delivering the ball |
| `non_striker` | String | Batter at the non-striker's end |
| `batsman_runs` | Integer | Runs scored off the bat (`0`, `1`, `2`, `3`, `4`, `6`, etc.) |
| `extra_runs` | Integer | Total extra runs awarded on the delivery |
| `total_runs` | Integer | Total runs on the delivery (`batsman_runs + extra_runs`) |
| `extras_type` | String (Nullable) | Type of extra (`wides`, `noballs`, `legbyes`, `byes`, `penalty`, or `NULL`) |
| `is_wicket` | Integer (`0`/`1`) | Binary flag indicating whether a wicket fell on this delivery |
| `player_dismissed` | String (Nullable) | Name of dismissed batter (`NULL` if `is_wicket = 0`) |
| `dismissal_kind` | String (Nullable) | Mode of dismissal (`caught`, `bowled`, `lbw`, `run out`, `stumped`, `caught and bowled`, `hit wicket`, `retired hurt`, `retired out`, `obstructing the field`) |
| `fielder` | String (Nullable) | Fielder involved in catch, stumping, or run out |

---

## 4. Known Data Quality Considerations & Integrity Rules

1. **No Fabrication Policy:** Missing values (such as missing `city`, missing `winner` on abandoned matches, or any missing/malformed `ball`/`over` entries) will **never** be guessed or filled with `0`. They will be audited, categorized, and either cleanly preserved as `NULL` or explicitly excluded with documented counts in `data_quality_report.md`.
2. **Super Over Exclusion Rule:** Innings `> 2` (Super Overs) are excluded from standard IPL career/season batting and bowling aggregates under official IPL statistical conventions, while retained with an `IS_SUPER_OVER` flag for transparency.
3. **Franchise & Venue Normalization:** Historical team names will be mapped to a canonical franchise identity alongside their original season name so users can analyze both historical and unified franchise records cleanly.
4. **Season String Standardization:** Seasons formatted as `2007/08`, `2009/10`, and `2020/21` will be mapped to standardized integer years (`2008`, `2010`, `2020`) while keeping the raw label for traceability.
5. **External Verification Requirement:** At least 5 prominent IPL players (covering both batters and bowlers) will be cross-checked in Phase 5 against official IPL (`iplt20.com`) / ESPNcricinfo career or matching-season statistics, documenting exact scope and any minor Cricsheet vs. official scorecard variances (e.g., retired hurt vs. retired out, or pre-2024 vs. post-2024 cutoff).
