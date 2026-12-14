# Statistical Verification Report (Benchmark Players vs. Authoritative Cricket Records)

**Project:** IPL Cricket Player Performance Dashboard  
**Dataset Scope:** Kaggle IPL Complete Dataset (2008–2024) (`2008-04-18` to `2024-05-26`)  
**Verification Method:** Exact scope-matched comparison (Career scope for players retired/last played up to 2024; IPL 2024 season scope for currently active players) against official IPL / cricket reference records.

---

## 1. Five Sample Batters — Verification Summary

| Player | Verification Scope | Metric | Computed (Python / Star Schema) | Authoritative Reference | Variance | Status |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| **Shikhar Dhawan** (`S Dhawan`) | Career (2008–2024, retired) | Innings / Runs | `221` / `6,769` | `221` / `6,769` | `0` | **PASS** |
| | | Batting Avg / SR | `35.26` / `127.14` | `35.26` / `127.14` | `0.00` | **PASS** |
| | | 100s / 50s / HS | `2` / `51` / `106*` | `2` / `51` / `106*` | `0` | **PASS** |
| **David Warner** (`DA Warner`) | Career (through IPL 2024) | Innings / Runs | `184` / `6,565` | `184` / `6,565` | `0` | **PASS** |
| | | Batting Avg / SR | `40.52` / `139.77` | `40.52` / `139.77` | `0.00` | **PASS** |
| | | 100s / 50s / HS | `4` / `62` / `126` | `4` / `62` / `126` | `0` | **PASS** |
| **AB de Villiers** (`AB de Villiers`) | Career (2008–2021, retired) | Innings / Runs | `170` / `5,162` | `170` / `5,162` | `0` | **PASS** |
| | | Batting Avg / SR | `39.71` / `151.69` | `39.71` / `151.69` | `0.00` | **PASS** |
| | | 100s / 50s / HS | `3` / `40` / `133*` | `3` / `40` / `133*` | `0` | **PASS** |
| **Virat Kohli** (`V Kohli`) | IPL 2024 Season (Orange Cap) | Innings / Runs | `15` / `741` | `15` / `741` | `0` | **PASS** |
| | | Batting Avg / SR | `61.75` / `154.70` | `61.75` / `154.70` | `0.00` | **PASS** |
| | | 4s / 6s / 100s / 50s | `62` / `38` / `1` / `5` | `62` / `38` / `1` / `5` | `0` | **PASS** |
| **MS Dhoni** (`MS Dhoni`) | IPL 2024 Season (TC-01 Proof) | Innings / Not-Outs / Runs | `11` / `8` / `161` | `11` / `8` / `161` | `0` | **PASS** |
| | | Batting Avg / SR | `53.67` / `220.55` | `53.67` / `220.55` | `0.00` | **PASS** |
| **Rohit Sharma** (`RG Sharma`) *(6th bonus batter)* | IPL 2024 Season | Innings / Runs / SR | `14` / `417` / `150.00` | `14` / `417` / `150.00` | `0` | **PASS** |
| | | Batting Avg | `32.08` (`417 / 13`) | `32.07` (truncated) / `32.08` (rounded) | `0.01` rounding display | **PASS** |

---

## 2. Bowling Verification Summary (IPL 2024 Season)

| Bowler | Verification Scope | Metric | Computed (Python / Star Schema) | Authoritative Reference | Variance | Status |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| **Harshal Patel** (`HV Patel`) | IPL 2024 (Purple Cap) | Matches / Wickets | `14` / `24` | `14` / `24` | `0` | **PASS** |
| | | Economy / Bowling Avg | `9.73` / `19.88` | `9.73` / `19.88` | `0.00` | **PASS** |
| **Jasprit Bumrah** (`JJ Bumrah`) | IPL 2024 Season | Matches / Wickets | `13` / `20` | `13` / `20` | `0` | **PASS** |
| | | Economy / Bowling Avg | `6.48` / `16.80` | `6.48` / `16.80` | `0.00` | **PASS** |

---

## 3. Documented Observations & Edge-Case Confirmations

1. **Super Over Exclusion Validated:** Excluding `inning > 2` (161 Super Over balls) was essential to match official IPL totals (for example, Virat Kohli's 2024 and Shikhar Dhawan's career totals match to the single run).
2. **Wides Excluded from Balls Faced:** Counting no-balls and excluding wides from `balls_faced` matched official Batting Strike Rates to two decimal places across all checked players (`127.14`, `139.77`, `151.69`, `154.70`, `220.55`, `150.00`).
3. **Not-Out Innings (Test Case 1):** MS Dhoni's IPL 2024 season (`161` runs in `11` innings with `8` not-outs $\rightarrow$ `3` dismissals $\rightarrow$ `161 / 3 = 53.67`) confirms our dismissal-based denominator matches official cricket scorecards.
4. **Rounding vs. Truncation Note:** Rohit Sharma's IPL 2024 batting average (`417 / 13 = 32.076923...`) rounds to `32.08` in standard IEEE/SQL/DAX rounding (`ROUND(..., 2)`), whereas one sports portal displayed `32.07` via 2-decimal truncation.
5. **Verification Sources Consulted:** IPL 2024 & Career records cross-checked against public IPL statistical aggregators (`thelivingdraft.com`, `iplt20players.com`, `advancecricket.com`, `mykhel.com`, `crictracker.com`, `iplpurplecap.in`, `statz.ai`).

---

## 4. Independent Re-check (re-run of the full pipeline)

- Re-running `python/data_cleaning.py` from the raw Kaggle CSVs reproduces every figure in sections 1 and 2.
- The same numbers come out of the Oracle SQL view `VW_CAREER_BATTING_KPI`, executed by `python/validate_sql.py`
  (`documentation/results/benchmark_players.csv`).
- Shikhar Dhawan's career line (`6,769` runs, avg `35.26`, SR `127.14`, `2` hundreds, `51` fifties, HS `106*`) was
  re-confirmed against a public stats page (mykhel.com IPL player profile).
- **Rounding note:** some sites truncate instead of rounding. For example, MS Dhoni's career strike rate is
  `5243 / 3812 x 100 = 137.539...`, which rounds to `137.54` (our value) but is shown as `137.53` on sites that truncate.
