# Data Quality & Preprocessing Audit Report

**Project:** IPL Cricket Player Performance Dashboard  
**Dataset:** Kaggle IPL Complete Dataset (2008–2024) (`patrickb1912/ipl-complete-dataset-20082020`, Version 3)  
**Source Files:** `data/raw/matches.csv` & `data/raw/deliveries.csv`  
**Audit Script:** [`python/data_cleaning.py`](../python/data_cleaning.py)

---

## 1. Raw Dataset Inventory

| File | Total Rows | Total Columns | Date / Scope Coverage |
| :--- | :---: | :---: | :--- |
| `matches.csv` | **1,095** | **20** | 2008-04-18 to 2024-05-26 (17 IPL Seasons) |
| `deliveries.csv` | **260,920** | **17** | Ball-by-ball across innings 1–6 (260,759 regular + 161 Super Over balls) |

---

## 2. Missing-Value Audit & Treatment Decisions

### 2.1 `matches.csv` Missing Values
| Column | Raw Null Count | Root Cause | Treatment Applied (No-Fabrication Policy) |
| :--- | :---: | :--- | :--- |
| `city` | **51** | Missing city for UAE matches (`Dubai International Cricket Stadium`: 33; `Sharjah Cricket Stadium`: 18 across 2014 & 2020/21) | **Deterministic geographical backfill** from stadium name (`Dubai`, `Sharjah`) $\rightarrow$ **0 nulls remaining** in `DIM_VENUE`. |
| `player_of_match` | **5** | Abandoned / `no result` matches (`501265`, `829763`, `829813`, `1178424`, `1359519`) | **Preserved as `NULL`**. Never fabricated. |
| `winner` | **5** | Same 5 `no result` matches | **Preserved as `NULL`**. |
| `result_margin` | **19** | 5 `no result` matches + 14 `tie` matches (decided by Super Over/boundary count) | **Preserved as `NULL`**. |
| `target_runs` / `target_overs` | **3** | Matches abandoned before second innings began | **Preserved as `NULL`**. |
| `method` | **1,074** | Only populated (`D/L`) when Duckworth–Lewis–Stern applied (21 matches) | **Preserved as `NULL`** for normal matches. |

### 2.2 `deliveries.csv` Missing Values
| Column | Raw Null Count | Root Cause | Treatment Applied |
| :--- | :---: | :--- | :--- |
| `extras_type` | **246,795** | Normal deliveries with no extras (`extra_runs = 0`) | Treated safely as `'none'` in flag logic (`COALESCE(extras_type, 'none')` in SQL). |
| `player_dismissed` | **247,970** | Deliveries where no wicket fell (`is_wicket = 0`) | Preserved as `NULL`. |
| `dismissal_kind` | **247,970** | Deliveries where no wicket fell | Preserved as `NULL`. |
| `fielder` | **251,566** | Bowled, LBW, caught-and-bowled, hit wicket, or non-wicket balls | Preserved as `NULL`. |

---

## 3. Duplicate, Referential Integrity & Consistency Checks

| Audit Check | Observed Result | Status |
| :--- | :---: | :---: |
| Exact duplicate rows in `matches.csv` | **0** | PASS |
| Duplicate primary keys (`id`) in `matches.csv` | **0** | PASS |
| Exact duplicate rows in `deliveries.csv` | **0** | PASS |
| Composite key duplicates `(match_id, inning, over, ball, batter, bowler)` | **0** | PASS |
| Orphan `deliveries.match_id` not present in `matches.id` | **0** | PASS |
| Arithmetic check (`batsman_runs + extra_runs != total_runs`) | **0** | PASS |
| Missing/invalid `over` (`<0` or `>19`) or `ball` (`<1` or `NULL`) (**Test Case 3**) | **0** | PASS (and guarded in code) |

---

## 4. Entity Standardization & Domain Transformations

1. **Season Normalization (`17` seasons):** Standardized multi-year season strings (`2007/08` $\rightarrow$ `2008`, `2009/10` $\rightarrow$ `2010`, `2020/21` $\rightarrow$ `2020`) while preserving `season_label` in `DIM_SEASON`.
2. **Franchise Rebranding (`19` raw names $\rightarrow$ `15` canonical franchises):**
   - `Delhi Daredevils` $\rightarrow$ `Delhi Capitals`
   - `Kings XI Punjab` $\rightarrow$ `Punjab Kings`
   - `Rising Pune Supergiants` $\rightarrow$ `Rising Pune Supergiant`
   - `Royal Challengers Bangalore` $\rightarrow$ `Royal Challengers Bengaluru`
   - *(Note: `Deccan Chargers` 2008–2012 and `Sunrisers Hyderabad` 2013–2024 are preserved as distinct legal franchises per IPL history.)*
3. **Venue Standardization (`58` raw strings $\rightarrow$ `36` canonical stadiums):** Merged city-suffix variations and official renamings (e.g., `Feroz Shah Kotla` $\rightarrow$ `Arun Jaitley Stadium, Delhi`; `Sardar Patel Stadium, Motera` $\rightarrow$ `Narendra Modi Stadium, Ahmedabad`; `M.Chinnaswamy Stadium` $\rightarrow$ `M Chinnaswamy Stadium, Bengaluru`).
4. **Super Over Filtering (`161` deliveries in `inning IN (3, 4, 5, 6)`):** Excluded from standard batting and bowling fact tables (`FACT_BATTING_INNINGS`, `FACT_BOWLING_INNINGS`) per official IPL record-keeping rules, while retaining `is_super_over_match` on `DIM_MATCH`.

---

## 5. Missing Balls Data Policy (Test Case 3 Compliance)

Although the downloaded Version 3 Kaggle dataset contains **0** missing or invalid `over`/`ball` records, [`python/data_cleaning.py`](../python/data_cleaning.py) enforces strict validation before any rate calculation:
- Any delivery with `NULL`, negative, or non-numeric `over`/`ball` is quarantined into `anomalies_df` and **excluded** from `balls_faced` and `legal_balls_bowled` rather than coerced to `0`.
- Why: Replacing missing `ball` counts with `0` or retaining rows with missing denominators understates balls faced / overs bowled, artificially inflating **Batting Strike Rate** and distorting **Economy Rate**.
- This safeguard is explicitly unit-tested in Phase 9 (**Test Case 3**).
