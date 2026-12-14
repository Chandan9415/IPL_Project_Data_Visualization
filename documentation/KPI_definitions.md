# KPI Definitions & Cricket Statistical Methodology

This document establishes the **Single Source of Truth** for every metric calculated across **Python (Google Colab)**, **Oracle SQL**, and **Microsoft Power BI (DAX)**. All three layers must implement these exact rules so numbers reconcile to the decimal.

---

## 1. Fundamental Cricket Counting Concepts (Crucial Distinctions)

Before calculating averages or rates, it is essential to distinguish three often-confused counts:

| Concept | Definition in Cricket | What Is Included? | What Is Excluded? |
| :--- | :--- | :--- | :--- |
| **Innings (Batting)** | An appearance where a batter either faces at least 1 delivery (including wides), is at the non-striker's end during a valid appearance, or is dismissed (`player_dismissed = batter`). | Regular IPL innings (`inning IN (1, 2)`) where the player stepped onto the crease (`batter`, `non_striker`, or `player_dismissed`). | Matches where the player was in the squad/XI but did not come out to bat (`DNB`), and Super Overs (`inning > 2`). |
| **Balls Faced (Batter)** | Deliveries charged to a batter for **Batting Strike Rate**. | Fair deliveries + **No-balls** (`extras_type != 'wides'` or `extras_type IS NULL`). A batter can score off a no-ball, so cricket statistics count no-balls in balls faced. | **Wides** (`extras_type = 'wides'`), Super Overs (`inning > 2`), and rows with missing/invalid `ball` metadata. |
| **Legal Deliveries (Bowler)** | Valid balls bowled toward the 6-ball over count, used for **Overs Bowled** and **Economy Rate**. | Deliveries that are neither wides nor no-balls (`extras_type NOT IN ('wides', 'noballs')` or `extras_type IS NULL`). Note: Byes, leg-byes, and penalty balls *are* legal deliveries. | **Wides** (`wides`), **No-balls** (`noballs`), Super Overs (`inning > 2`), and rows with missing/invalid `ball` metadata. |

> **Why this matters:** A single no-ball counts as **+1 Ball Faced** for the batter (affecting Batting Strike Rate) and **+0 Legal Deliveries** for the bowler (so the bowler must re-bowl the ball), while still charging **+1 No-Ball Run + any bat runs** to the bowler's runs conceded!

---

## 2. Batting KPIs (Standard Regular Innings: `inning IN (1, 2)`)

| KPI Name | Cricket Formula | Implementation Rule (Python / Oracle SQL / DAX) | Edge-Case / Null Rule |
| :--- | :--- | :--- | :--- |
| **Total Runs** | $\sum \text{batsman\_runs}$ | Sum of runs scored off the bat (`batsman_runs`) across regular innings. | Excludes `extra_runs` and Super Overs (`inning > 2`). |
| **Total Innings** | Count of distinct `(match_id, inning)` appearances | Distinct `(match_id, inning)` where player appears as `batter`, `non_striker`, or `player_dismissed`. | Note: Inning where a player stood at `non_striker` without facing a ball or being run out still counts as an official innings batted if they faced or were out; check `batter` + `non_striker` union carefully and validate in Phase 5! |
| **Dismissals (Outs)** | Count of times player was dismissed | Count of rows where `is_wicket = 1` AND `player_dismissed = player` AND `dismissal_kind NOT IN ('retired hurt')`. | **`retired hurt` is NOT a dismissal** (player is treated as Not Out unless they return and get out later). `retired out` *is* a dismissal. |
| **Not-Out Innings** | $\text{Total Innings} - \text{Dismissals}$ | Computed per player across selected scope (career or season). | Must be $\ge 0$. Verified by **Test Case 1**. |
| **Batting Average** | $\dfrac{\text{Total Runs}}{\text{Dismissals}}$ | Divide total runs by **Dismissals** (NOT Total Innings!). | If `Dismissals = 0`, return **`NULL` / Blank** (Oracle `NULLIF(dismissals, 0)`, DAX `DIVIDE(runs, dismissals, BLANK())`). Never return `0` or `Infinity`. |
| **Total Balls Faced** | Count of deliveries excluding wides | Rows where `batter = player` AND `COALESCE(extras_type, 'none') <> 'wides'` AND ball record is valid. | Rows with missing `ball`/`over` are flagged and excluded from rate calculations (**Test Case 3**). |
| **Batting Strike Rate** | $\left(\dfrac{\text{Total Runs}}{\text{Total Balls Faced}}\right) \times 100$ | Percentage-style scoring rate per 100 balls faced. | If `Balls Faced = 0`, return **`NULL` / Blank**. |
| **Total Fours (4s)** | Count of 4-run bat shots | Rows where `batsman_runs = 4` (excluding overthrows only if flagged; in Cricsheet `batsman_runs = 4` is the standard boundary proxy; note: rare 4 all-run without boundary cannot be distinguished without boundary flag—documented in Phase 5). | `0` if none scored. |
| **Total Sixes (6s)** | Count of 6-run bat shots | Rows where `batsman_runs = 6`. | `0` if none scored. |
| **Highest Score (HS)** | $\max(\text{Innings Runs})$ | Maximum runs scored by the player in a single `(match_id, inning)`, optionally accompanied by `*` if Not Out. | Tracked alongside an `is_not_out` flag in the player-match fact table. |
| **Boundary %** | $\dfrac{(4 \times \text{Fours}) + (6 \times \text{Sixes})}{\text{Total Runs}} \times 100$ | Share of a batter's runs coming from boundaries. | `NULL` if `Total Runs = 0`. |
| **50s / 100s** | Count of innings $\in [50, 99]$ and $\ge 100$ | Calculated at the `(match_id, inning, batter)` grain. | Standard IPL milestone counts. |

---

## 3. Bowling KPIs (Standard Regular Innings: `inning IN (1, 2)`)

### 3.1 Which Dismissals Count as Bowler Wickets?
In official cricket statistics, **only** the following `dismissal_kind` values credit a wicket to the bowler:
- `bowled`
- `caught`
- `caught and bowled`
- `lbw`
- `stumped`
- `hit wicket`

**Excluded from Bowler Wickets:** `run out`, `retired hurt`, `retired out`, `obstructing the field`.

### 3.2 Which Runs Count Against the Bowler (`runs_conceded`)?
A bowler is charged for runs off the bat plus **wides** and **no-balls**:
$$\text{Runs Conceded} = \text{batsman\_runs} + \begin{cases} \text{extra\_runs} & \text{if } \text{extras\_type} \in \{\text{'wides'}, \text{'noballs'}\} \\ 0 & \text{if } \text{extras\_type} \in \{\text{'byes'}, \text{'legbyes'}, \text{'penalty'}\} \end{cases}$$

### 3.3 Bowling Formulas

| KPI Name | Cricket Formula | Implementation Rule | Edge-Case / Null Rule |
| :--- | :--- | :--- | :--- |
| **Total Wickets** | Count of bowler-credited dismissals | `is_wicket = 1 AND dismissal_kind IN ('bowled','caught','caught and bowled','lbw','stumped','hit wicket')` | Never count `run out` toward bowler wickets. |
| **Legal Deliveries Bowled** | Count of valid balls | `COALESCE(extras_type, 'none') NOT IN ('wides', 'noballs')` with valid `ball` record. | Used for overs and economy rate. |
| **Overs Bowled (Decimal Cricket Notation)** | $\lfloor \text{Legal Balls} / 6 \rfloor + \dfrac{\text{Legal Balls} \bmod 6}{10}$ | For display only (e.g., 22 legal balls = `3.4` overs). **Never** divide runs directly by `3.4`! | For math, always use true overs: `Legal Balls / 6.0`. |
| **Bowling Average** | $\dfrac{\text{Runs Conceded}}{\text{Total Wickets}}$ | Average runs conceded per wicket taken. | `NULL` / Blank if `Total Wickets = 0`. Lower is better. |
| **Economy Rate** | $\dfrac{\text{Runs Conceded}}{\text{Legal Deliveries} / 6.0}$ | Average runs conceded per 6-ball over (`(Runs Conceded * 6.0) / Legal Deliveries`). | `NULL` / Blank if `Legal Deliveries = 0`. Lower is better. |
| **Bowling Strike Rate** | $\dfrac{\text{Legal Deliveries}}{\text{Total Wickets}}$ | Average legal balls bowled per wicket taken. | `NULL` / Blank if `Total Wickets = 0`. Lower is better. |
| **Dot Ball %** | $\dfrac{\text{Dot Balls}}{\text{Legal Deliveries}} \times 100$ | Where a dot ball is a legal delivery with `total_runs = 0` (or `runs_conceded = 0`). | `NULL` / Blank if `Legal Deliveries = 0`. |

---

## 4. Team, Match & Season KPIs

| KPI Name | Definition |
| :--- | :--- |
| **Total Matches** | `COUNT(DISTINCT match_id)` in `DIM_MATCH` (or filtered by season/team). |
| **Team Wins** | Count of matches where `winner = team_name`. |
| **Win Percentage** | `(Team Wins / Matches With Result) * 100` (or total matches played; clearly labeled). |
| **Player of the Match (POTM)** | Count of matches where `player_of_match = player_name`. |
| **Top Performers by Season** | Season-partitioned rankings (`PARTITION BY season_year ORDER BY total_runs DESC` for Orange Cap race; `ORDER BY total_wickets DESC` for Purple Cap race). |

---

## 5. Ranking & Tie-Handling Rules (**Test Case 2**)

When two or more players share identical performance values (e.g., equal runs or equal wickets in a season):

- **`RANK()` (Competition Ranking):** Assigns the same rank to tied players and **skips** subsequent rank numbers (`1, 2, 2, 4`).
- **`DENSE_RANK()` (Dense Ranking — Primary Standard for Leaderboards):** Assigns the same rank to tied players **without** leaving gaps (`1, 2, 2, 3`).
- **`ROW_NUMBER()` (Deterministic Unique Ordering):** Breaks ties using secondary cricket tie-breakers (e.g., higher strike rate / fewer balls faced for batters; better economy rate / fewer runs conceded for bowlers; alphabetical `player_name` as final deterministic fallback).

In Power BI DAX, leaderboards use `RANKX(ALLSELECTED(...), [Measure], , DESC, DENSE)` so tied players receive identical ranks cleanly.

---

## 6. Missing Data & Integrity Rules (**Test Case 3**)

- If any delivery rows contain `NULL`, negative, or non-numeric values in `ball`, `over`, `batsman_runs`, or `total_runs`, **do not impute `0`**.
- Flag affected records in a dedicated audit table (`DQ_BALL_ANOMALIES` / `data_quality_report.md`) and exclude incomplete ball records from denominator-sensitive rates (Strike Rate, Economy Rate) while documenting exact counts and impact.
