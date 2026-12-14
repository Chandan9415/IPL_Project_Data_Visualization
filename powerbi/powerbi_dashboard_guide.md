# Power BI Desktop Build & Oracle Connection Guide (Phase 8)

This guide walks you step by step through connecting **Microsoft Power BI Desktop** to your **Oracle SQL** warehouse (or directly to `data/processed/*.csv`), modeling the Star Schema, loading the theme & DAX measures, and building all **5 interactive dashboard pages**.

> **Important Note on `.pbix` Deliverable:** Power BI `.pbix` files are proprietary Microsoft binary archives created interactively in **Power BI Desktop**. Save your assembled workbook as `powerbi/IPL_Dashboard.pbix` after completing the steps below.

---

## 1. Connecting Power BI Desktop to Oracle Database

### Option A: Connect Directly to Oracle 21c XE (Recommended)
1. **Start Oracle Services (Windows PowerShell as Administrator):**
   ```powershell
   net start OracleServiceXE
   net start OracleOraDB21Home1TNSListener
   ```
2. **Verify Oracle Driver (ODAC / ODP.NET):**
   - Power BI Desktop (64-bit) requires the **64-bit Oracle Data Access Components (ODAC)** or Oracle Client matching your Power BI architecture.
   - If you get *"The recommended provider ('Oracle.DataAccess.Client') is not installed"*, download **64-bit ODAC** from Oracle Technology Network or install `Oracle.ManagedDataAccess`.
3. **Connect Inside Power BI Desktop:**
   - Open **Power BI Desktop** $\rightarrow$ **Get Data** $\rightarrow$ **Database** $\rightarrow$ **Oracle database**.
   - **Server:** `localhost:1521/XEPDB1` (or your XE TNS alias such as `XE`).
   - **Data Connectivity Mode:** Choose **Import** (fastest for DAX `RANKX` and 16k-row facts) or **DirectQuery** (live query against Oracle views).
   - Select the 7 Star Schema tables (`DIM_SEASON`, `DIM_TEAM`, `DIM_VENUE`, `DIM_PLAYER`, `DIM_MATCH`, `FACT_BATTING_INNINGS`, `FACT_BOWLING_INNINGS`) or the pre-aggregated views (`VW_CAREER_BATTING_KPI`, `VW_SEASON_BATTING_KPI`, etc.) and click **Load**.

### Option B: Fast Local CSV Import (Zero-Driver Fallback)
If Oracle Client drivers are not installed yet, click **Get Data $\rightarrow$ Text/CSV** and import the 7 Star Schema CSVs from `data/processed/`. Because Python and Oracle share the exact same schema and column names, every DAX measure in `powerbi/dax_measures.dax` works identically.

---

## 2. Data Model Relationships (Model View)

Configure the following **1-to-Many (`1:*`) Single-Direction** relationships:

| From (Dimension `1`) | To (Fact / Bridge `*`) | Cardinality | Active? |
| :--- | :--- | :---: | :---: |
| `DIM_SEASON[season_id]` | `DIM_MATCH[season_id]` | `1:*` | Yes |
| `DIM_SEASON[season_id]` | `FACT_BATTING_INNINGS[season_id]` | `1:*` | Yes |
| `DIM_SEASON[season_id]` | `FACT_BOWLING_INNINGS[season_id]` | `1:*` | Yes |
| `DIM_VENUE[venue_id]` | `DIM_MATCH[venue_id]` | `1:*` | Yes |
| `DIM_PLAYER[player_id]` | `FACT_BATTING_INNINGS[player_id]` | `1:*` | Yes |
| `DIM_PLAYER[player_id]` | `FACT_BOWLING_INNINGS[player_id]` | `1:*` | Yes |
| `DIM_TEAM[team_id]` | `FACT_BATTING_INNINGS[team_id]` | `1:*` | Yes |
| `DIM_TEAM[team_id]` | `FACT_BOWLING_INNINGS[team_id]` | `1:*` | Yes |
| `DIM_TEAM[team_id]` | `DIM_MATCH[winner_id]` | `1:*` | **No** (activated by `USERELATIONSHIP` in `Team Wins`) |
| `DIM_MATCH[match_id]` | `FACT_BATTING_INNINGS[match_id]` | `1:*` | Yes |
| `DIM_MATCH[match_id]` | `FACT_BOWLING_INNINGS[match_id]` | `1:*` | Yes |

### Disconnected Tables for Page 4 (Player Comparison)
Under **Modeling $\rightarrow$ New Table**, create two disconnected selector tables:
```dax
Player_A = DISTINCT(DIM_PLAYER[player_name])
Player_B = DISTINCT(DIM_PLAYER[player_name])
```
Do **not** create relationships from `Player_A` or `Player_B` to any table—the DAX `CALCULATE(..., REMOVEFILTERS(DIM_PLAYER), DIM_PLAYER[player_name] = [Player A Selected])` measures handle filtering independently!

---

## 3. Apply Theme & Load DAX Measures

1. Go to **View $\rightarrow$ Themes $\rightarrow$ Browse for themes** and select [`powerbi/ipl_theme.json`](ipl_theme.json).
2. Create a dedicated `_Measures` table (**Home $\rightarrow$ Enter Data** $\rightarrow$ name it `_Measures`) and paste the measures from [`powerbi/dax_measures.dax`](dax_measures.dax).

---

## 4. Dashboard Blueprint (5 Interactive Pages)

### Global Slicers (Place across top/left panel & sync across Pages 1, 2, 3, and 5)
- `DIM_SEASON[season_year]` (Dropdown / Tile slicer)
- `DIM_TEAM[team_name]` (Dropdown with Search)
- `DIM_PLAYER[player_name]` (Dropdown with Search)
- `DIM_VENUE[venue_name]` (Dropdown with Search)

### Page 1: IPL Overview
- **4 KPI Cards:** `Total Matches` (`1,095`), `Total Batting Runs`, `Total Bowler Wickets`, `Total Players` (`741`).
- **Line & Clustered Column Chart:** X-axis = `DIM_SEASON[season_year]`, Y-axis = `Total Batting Runs`, Line Y-axis = `Batting Strike Rate` (shows scoring explosion across seasons).
- **Horizontal Bar Chart (Left):** Axis = `DIM_PLAYER[player_name]`, Value = `Total Batting Runs` — Top N Filter: Top `10` by `Total Batting Runs`.
- **Horizontal Bar Chart (Right):** Axis = `DIM_PLAYER[player_name]`, Value = `Total Bowler Wickets` — Top N Filter: Top `10` by `Total Bowler Wickets`.

### Page 2: Batting Performance
- **5 KPI Cards:** `Total Batting Runs`, `Batting Average`, `Batting Strike Rate`, `Total Fours`, `Total Sixes`.
- **Leaderboard Table:** Columns = `Batting Rank (Dense)`, `DIM_PLAYER[player_name]`, `Total Innings`, `Not-Out Innings`, `Total Batting Runs`, `Highest Score`, `Batting Average`, `Batting Strike Rate`, `Total Fours`, `Total Sixes`.
- **Scatter Chart:** X-axis = `Batting Average`, Y-axis = `Batting Strike Rate`, Size = `Total Batting Runs`, Legend/Detail = `DIM_PLAYER[player_name]` (filter `Total Batting Runs >= 500`).
- **Line Chart (Drill-Down Enabled):** Axis Hierarchy = `DIM_SEASON[season_year]` $\rightarrow$ `DIM_MATCH[match_date]`, Values = `Total Batting Runs`, Secondary = `Batting Strike Rate`.

### Page 3: Bowling Performance
- **5 KPI Cards:** `Total Bowler Wickets`, `Bowling Average`, `Economy Rate`, `Bowling Strike Rate`, `Dot Ball %`.
- **Leaderboard Table:** Columns = `Bowling Rank (Dense)`, `DIM_PLAYER[player_name]`, `Innings Bowled`, `Overs Bowled (Display)`, `Runs Conceded`, `Total Bowler Wickets`, `Bowling Average`, `Economy Rate`, `Bowling Strike Rate`.
- **Clustered Bar Chart:** Top 10 Bowlers by `Total Bowler Wickets` with data labels.
- **Line Chart:** Season-wise `Economy Rate` and `Bowling Strike Rate` trend (`2008`–`2024`).

### Page 4: Player Comparison (Head-to-Head)
- **2 Slicers:** `Player_A[player_name]` (e.g., `V Kohli`) and `Player_B[player_name]` (e.g., `RG Sharma` or `DA Warner`), plus `DIM_SEASON[season_year]` slicer.
- **Side-by-Side KPI Cards:** `Player A Runs` vs `Player B Runs`, `Player A Batting Avg` vs `Player B Batting Avg`, `Player A Strike Rate` vs `Player B Strike Rate`, `Player A Wickets` vs `Player B Wickets`.
- **Clustered Column Chart:** Metric Comparison (`Fours` vs `Sixes`, `Player A` vs `Player B`).
- **Dual-Line Season Trajectory Chart:** X-axis = `DIM_SEASON[season_year]`, Y-axis = `Player A Runs` and `Player B Runs`.

### Page 5: Season Analysis (with Drill-Through)
- **Orange Cap & Purple Cap Cards / Tables:** Top 5 Batters and Top 5 Bowlers filtered by `DIM_SEASON[season_year]`.
- **Team Performance Matrix:** Rows = `DIM_TEAM[team_name]`, Values = `Team Matches Played`, `Team Wins`, sorted by `Team Wins` descending.
- **Highest Individual Scores Table:** `DIM_PLAYER[player_name]`, `DIM_MATCH[match_date]`, `DIM_TEAM[team_short_code]`, `MAX(FACT_BATTING_INNINGS[runs_scored])`.
- **Best Bowling Figures Table:** `DIM_PLAYER[player_name]`, `MAX(FACT_BOWLING_INNINGS[wickets_taken])`, `MIN(FACT_BOWLING_INNINGS[runs_conceded])`.
- **Drill-Through Configuration:** On Page 2 or a dedicated `Player Detail` page, drag `DIM_PLAYER[player_name]` into **Drill-through fields** so right-clicking any player on Page 1 or Page 5 opens their full career breakdown!

---

## 5. Troubleshooting Common Issues

| Issue | Cause | Fix |
| :--- | :--- | :--- |
| *Oracle client provider not found* | Missing 64-bit ODAC driver | Install 64-bit Oracle ODAC or use **Option B** (import `data/processed/*.csv`). |
| *ORA-12154: TNS could not resolve connect identifier* | Incorrect service name or stopped listener | Use `localhost:1521/XEPDB1` directly and verify `OracleOraDB21Home1TNSListener` is running. |
| *Ambiguous paths between `DIM_TEAM` and `DIM_MATCH`* | Multiple team FK columns (`team1_id`, `team2_id`, `winner_id`) | Keep only `FACT_*[team_id]` active; mark `DIM_MATCH[winner_id]` inactive and activate via `USERELATIONSHIP`. |
| *Blank Batting Average for a player* | `Total Dismissals = 0` (always Not Out) | Intended behavior (**Test Case 1**) — never coerce `DIVIDE(..., 0)` to `0`. |
