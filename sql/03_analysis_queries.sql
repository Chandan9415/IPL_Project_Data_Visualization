-- =============================================================================
-- IPL Cricket Player Performance Dashboard - Oracle SQL Analytical Queries
-- Phase 7: Joins, Aggregations, Subqueries, Analytical Functions & Tie Handling
-- Target RDBMS: Oracle Database 19c / 21c XE / Oracle Live SQL
-- =============================================================================

-- -----------------------------------------------------------------------------
-- QUERY 1: Data Validation & Reconciliation Check (Totals & Not-Out Integrity)
-- -----------------------------------------------------------------------------
SELECT
    COUNT(DISTINCT m.match_id)                     AS total_matches,
    COUNT(DISTINCT s.season_year)                  AS total_seasons,
    SUM(b.runs_scored)                             AS total_bat_runs,
    SUM(b.is_dismissed)                            AS total_dismissals,
    SUM(b.is_not_out)                              AS total_not_outs,
    (SELECT SUM(w.wickets_taken) FROM FACT_BOWLING_INNINGS w) AS total_bowler_wickets
FROM DIM_MATCH m
JOIN DIM_SEASON s ON m.season_id = s.season_id
JOIN FACT_BATTING_INNINGS b ON m.match_id = b.match_id;

-- -----------------------------------------------------------------------------
-- QUERY 2: Top 10 Batsmen by Career Total Runs (with Average, SR & Tie Ranks)
-- -----------------------------------------------------------------------------
SELECT
    p.player_name,
    COUNT(b.batting_inning_id)                                                  AS innings,
    SUM(b.is_dismissed)                                                         AS dismissals,
    SUM(b.is_not_out)                                                           AS not_outs,
    SUM(b.runs_scored)                                                          AS total_runs,
    SUM(b.balls_faced)                                                          AS balls_faced,
    MAX(b.runs_scored)                                                          AS highest_score,
    SUM(b.fours)                                                                AS fours,
    SUM(b.sixes)                                                                AS sixes,
    ROUND(SUM(b.runs_scored) / NULLIF(SUM(b.is_dismissed), 0), 2)               AS batting_average,
    ROUND((SUM(b.runs_scored) * 100.0) / NULLIF(SUM(b.balls_faced), 0), 2)      AS strike_rate,
    RANK()       OVER (ORDER BY SUM(b.runs_scored) DESC)                        AS comp_rank,
    DENSE_RANK() OVER (ORDER BY SUM(b.runs_scored) DESC)                        AS dense_rank,
    ROW_NUMBER() OVER (ORDER BY SUM(b.runs_scored) DESC,
                                SUM(b.balls_faced) ASC,
                                p.player_name ASC)                              AS unique_row_num
FROM FACT_BATTING_INNINGS b
JOIN DIM_PLAYER p ON b.player_id = p.player_id
GROUP BY p.player_id, p.player_name
ORDER BY total_runs DESC
FETCH FIRST 10 ROWS ONLY;

-- -----------------------------------------------------------------------------
-- QUERY 3: Top 10 Bowlers by Career Wickets (Demonstrates Tied Rank Handling - TC-02)
-- Note: SP Narine and R Ashwin are tied at 180 career wickets!
-- -----------------------------------------------------------------------------
SELECT
    p.player_name,
    COUNT(w.bowling_inning_id)                                                  AS innings_bowled,
    TRUNC(SUM(w.legal_balls_bowled) / 6)
        + MOD(SUM(w.legal_balls_bowled), 6) / 10.0                              AS overs_bowled,
    SUM(w.runs_conceded)                                                        AS runs_conceded,
    SUM(w.wickets_taken)                                                        AS total_wickets,
    ROUND(SUM(w.runs_conceded) / NULLIF(SUM(w.wickets_taken), 0), 2)            AS bowling_average,
    ROUND((SUM(w.runs_conceded) * 6.0) / NULLIF(SUM(w.legal_balls_bowled), 0), 2) AS economy_rate,
    ROUND(SUM(w.legal_balls_bowled) / NULLIF(SUM(w.wickets_taken), 0), 2)       AS bowling_strike_rate,
    RANK()       OVER (ORDER BY SUM(w.wickets_taken) DESC)                      AS comp_rank,
    DENSE_RANK() OVER (ORDER BY SUM(w.wickets_taken) DESC)                      AS dense_rank,
    ROW_NUMBER() OVER (ORDER BY SUM(w.wickets_taken) DESC,
                                (SUM(w.runs_conceded) * 6.0) / NULLIF(SUM(w.legal_balls_bowled), 0) ASC) AS tie_broken_rank
FROM FACT_BOWLING_INNINGS w
JOIN DIM_PLAYER p ON w.player_id = p.player_id
GROUP BY p.player_id, p.player_name
ORDER BY total_wickets DESC, economy_rate ASC
FETCH FIRST 10 ROWS ONLY;

-- -----------------------------------------------------------------------------
-- QUERY 4: Qualified Player Batting Averages (Min 1,000 Runs, HAVING Filter)
-- -----------------------------------------------------------------------------
SELECT
    p.player_name,
    COUNT(b.batting_inning_id)                                                  AS innings,
    SUM(b.is_not_out)                                                           AS not_outs,
    SUM(b.runs_scored)                                                          AS total_runs,
    ROUND(SUM(b.runs_scored) / NULLIF(SUM(b.is_dismissed), 0), 2)               AS batting_average,
    DENSE_RANK() OVER (
        ORDER BY ROUND(SUM(b.runs_scored) / NULLIF(SUM(b.is_dismissed), 0), 2) DESC
    )                                                                           AS avg_rank
FROM FACT_BATTING_INNINGS b
JOIN DIM_PLAYER p ON b.player_id = p.player_id
GROUP BY p.player_id, p.player_name
HAVING SUM(b.runs_scored) >= 1000 AND SUM(b.is_dismissed) > 0
ORDER BY batting_average DESC
FETCH FIRST 15 ROWS ONLY;

-- -----------------------------------------------------------------------------
-- QUERY 5: Qualified Player Batting Strike Rates (Min 500 Balls Faced)
-- -----------------------------------------------------------------------------
SELECT
    p.player_name,
    SUM(b.runs_scored)                                                          AS total_runs,
    SUM(b.balls_faced)                                                          AS balls_faced,
    SUM(b.fours)                                                                AS fours,
    SUM(b.sixes)                                                                AS sixes,
    ROUND((SUM(b.runs_scored) * 100.0) / NULLIF(SUM(b.balls_faced), 0), 2)      AS strike_rate,
    DENSE_RANK() OVER (
        ORDER BY ROUND((SUM(b.runs_scored) * 100.0) / NULLIF(SUM(b.balls_faced), 0), 2) DESC
    )                                                                           AS sr_rank
FROM FACT_BATTING_INNINGS b
JOIN DIM_PLAYER p ON b.player_id = p.player_id
GROUP BY p.player_id, p.player_name
HAVING SUM(b.balls_faced) >= 500
ORDER BY strike_rate DESC
FETCH FIRST 15 ROWS ONLY;

-- -----------------------------------------------------------------------------
-- QUERY 6: Season-Wise Performance Summary & Scoring Evolution
-- -----------------------------------------------------------------------------
SELECT
    s.season_year,
    COUNT(DISTINCT b.match_id)                                                  AS matches_played,
    SUM(b.runs_scored)                                                          AS total_bat_runs,
    SUM(b.fours)                                                                AS total_fours,
    SUM(b.sixes)                                                                AS total_sixes,
    ROUND((SUM(b.runs_scored) * 100.0) / NULLIF(SUM(b.balls_faced), 0), 2)      AS season_strike_rate,
    SUM(b.is_hundred)                                                           AS hundreds_scored,
    SUM(b.is_fifty)                                                             AS fifties_scored
FROM FACT_BATTING_INNINGS b
JOIN DIM_SEASON s ON b.season_id = s.season_id
GROUP BY s.season_year
ORDER BY s.season_year ASC;

-- -----------------------------------------------------------------------------
-- QUERY 7: Season-Wise Top Performers (Orange Cap & Purple Cap via PARTITION BY)
-- -----------------------------------------------------------------------------
WITH season_bat_ranked AS (
    SELECT
        s.season_year,
        p.player_name,
        SUM(b.runs_scored)                                                      AS season_runs,
        ROUND(SUM(b.runs_scored) / NULLIF(SUM(b.is_dismissed), 0), 2)           AS season_avg,
        ROUND((SUM(b.runs_scored) * 100.0) / NULLIF(SUM(b.balls_faced), 0), 2)  AS season_sr,
        DENSE_RANK() OVER (
            PARTITION BY s.season_year
            ORDER BY SUM(b.runs_scored) DESC
        )                                                                       AS orange_cap_rank
    FROM FACT_BATTING_INNINGS b
    JOIN DIM_SEASON s ON b.season_id = s.season_id
    JOIN DIM_PLAYER p ON b.player_id = p.player_id
    GROUP BY s.season_year, p.player_id, p.player_name
)
SELECT season_year, player_name, season_runs, season_avg, season_sr, orange_cap_rank
FROM season_bat_ranked
WHERE orange_cap_rank <= 3
ORDER BY season_year DESC, orange_cap_rank ASC;

-- -----------------------------------------------------------------------------
-- QUERY 8: Multi-Player Head-to-Head Comparison (5 Benchmark Batters)
-- -----------------------------------------------------------------------------
SELECT
    p.player_name,
    COUNT(b.batting_inning_id)                                                  AS innings,
    SUM(b.is_dismissed)                                                         AS dismissals,
    SUM(b.is_not_out)                                                           AS not_outs,
    SUM(b.runs_scored)                                                          AS total_runs,
    SUM(b.balls_faced)                                                          AS balls_faced,
    ROUND(SUM(b.runs_scored) / NULLIF(SUM(b.is_dismissed), 0), 2)               AS batting_average,
    ROUND((SUM(b.runs_scored) * 100.0) / NULLIF(SUM(b.balls_faced), 0), 2)      AS strike_rate,
    SUM(b.fours)                                                                AS fours,
    SUM(b.sixes)                                                                AS sixes,
    SUM(b.is_hundred)                                                           AS hundreds,
    SUM(b.is_fifty)                                                             AS fifties
FROM FACT_BATTING_INNINGS b
JOIN DIM_PLAYER p ON b.player_id = p.player_id
WHERE p.player_name IN ('V Kohli', 'S Dhawan', 'RG Sharma', 'DA Warner', 'MS Dhoni', 'AB de Villiers')
GROUP BY p.player_name
ORDER BY total_runs DESC;

-- -----------------------------------------------------------------------------
-- QUERY 9: Subquery Example — Players Who Scored > 500 Runs in Multiple Seasons
-- -----------------------------------------------------------------------------
SELECT
    player_name,
    COUNT(*)           AS seasons_500_plus,
    MAX(season_runs)   AS best_season_runs,
    SUM(season_runs)   AS runs_in_500_plus_seasons
FROM (
    SELECT
        s.season_year,
        p.player_name,
        SUM(b.runs_scored) AS season_runs
    FROM FACT_BATTING_INNINGS b
    JOIN DIM_SEASON s ON b.season_id = s.season_id
    JOIN DIM_PLAYER p ON b.player_id = p.player_id
    GROUP BY s.season_year, p.player_name
    HAVING SUM(b.runs_scored) >= 500
)
GROUP BY player_name
HAVING COUNT(*) >= 2
ORDER BY seasons_500_plus DESC, best_season_runs DESC;

-- -----------------------------------------------------------------------------
-- QUERY 10: Test Case 1 Verification — Not-Out Innings & Zero-Dismissal Null Check
-- -----------------------------------------------------------------------------
SELECT
    p.player_name,
    COUNT(b.batting_inning_id)                                    AS innings,
    SUM(b.is_dismissed)                                           AS dismissals,
    SUM(b.is_not_out)                                             AS not_outs,
    SUM(b.runs_scored)                                            AS total_runs,
    ROUND(SUM(b.runs_scored) / NULLIF(SUM(b.is_dismissed), 0), 2) AS batting_average
FROM FACT_BATTING_INNINGS b
JOIN DIM_PLAYER p ON b.player_id = p.player_id
GROUP BY p.player_id, p.player_name
HAVING SUM(b.is_dismissed) = 0 AND SUM(b.runs_scored) > 0
ORDER BY total_runs DESC
FETCH FIRST 10 ROWS ONLY;
