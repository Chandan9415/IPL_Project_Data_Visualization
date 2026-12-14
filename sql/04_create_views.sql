-- =============================================================================
-- IPL Cricket Player Performance Dashboard - Oracle SQL Views for Power BI
-- Phase 7: Pre-Joined, Tie-Aware Semantic Views Ready for DirectQuery / Import
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Career Batting KPIs View
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_CAREER_BATTING_KPI AS
SELECT
    p.player_id,
    p.player_name,
    p.primary_role_inferred,
    COUNT(DISTINCT b.match_id)                                                  AS matches_batted,
    COUNT(b.batting_inning_id)                                                  AS innings,
    SUM(b.is_dismissed)                                                         AS dismissals,
    SUM(b.is_not_out)                                                           AS not_outs,
    SUM(b.runs_scored)                                                          AS total_runs,
    SUM(b.balls_faced)                                                          AS balls_faced,
    MAX(b.runs_scored)                                                          AS highest_score,
    SUM(b.fours)                                                                AS fours,
    SUM(b.sixes)                                                                AS sixes,
    SUM(b.dot_balls_faced)                                                      AS dot_balls_faced,
    SUM(b.is_fifty)                                                             AS fifties,
    SUM(b.is_hundred)                                                           AS hundreds,
    ROUND(SUM(b.runs_scored) / NULLIF(SUM(b.is_dismissed), 0), 2)               AS batting_average,
    ROUND((SUM(b.runs_scored) * 100.0) / NULLIF(SUM(b.balls_faced), 0), 2)      AS strike_rate,
    ROUND(((SUM(b.fours) * 4 + SUM(b.sixes) * 6) * 100.0)
          / NULLIF(SUM(b.runs_scored), 0), 2)                                   AS boundary_pct,
    RANK()       OVER (ORDER BY SUM(b.runs_scored) DESC)                        AS runs_comp_rank,
    DENSE_RANK() OVER (ORDER BY SUM(b.runs_scored) DESC)                        AS runs_dense_rank
FROM FACT_BATTING_INNINGS b
JOIN DIM_PLAYER p ON b.player_id = p.player_id
GROUP BY p.player_id, p.player_name, p.primary_role_inferred;

-- -----------------------------------------------------------------------------
-- 2. Season-Wise Batting KPIs View (Supports Orange Cap & Season Trends)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_SEASON_BATTING_KPI AS
SELECT
    s.season_id,
    s.season_year,
    s.season_label,
    p.player_id,
    p.player_name,
    COUNT(DISTINCT b.match_id)                                                  AS matches_batted,
    COUNT(b.batting_inning_id)                                                  AS innings,
    SUM(b.is_dismissed)                                                         AS dismissals,
    SUM(b.is_not_out)                                                           AS not_outs,
    SUM(b.runs_scored)                                                          AS total_runs,
    SUM(b.balls_faced)                                                          AS balls_faced,
    MAX(b.runs_scored)                                                          AS highest_score,
    SUM(b.fours)                                                                AS fours,
    SUM(b.sixes)                                                                AS sixes,
    SUM(b.is_fifty)                                                             AS fifties,
    SUM(b.is_hundred)                                                           AS hundreds,
    ROUND(SUM(b.runs_scored) / NULLIF(SUM(b.is_dismissed), 0), 2)               AS batting_average,
    ROUND((SUM(b.runs_scored) * 100.0) / NULLIF(SUM(b.balls_faced), 0), 2)      AS strike_rate,
    DENSE_RANK() OVER (PARTITION BY s.season_year ORDER BY SUM(b.runs_scored) DESC) AS season_runs_dense_rank,
    RANK()       OVER (PARTITION BY s.season_year ORDER BY SUM(b.runs_scored) DESC) AS season_runs_comp_rank
FROM FACT_BATTING_INNINGS b
JOIN DIM_SEASON s ON b.season_id = s.season_id
JOIN DIM_PLAYER p ON b.player_id = p.player_id
GROUP BY s.season_id, s.season_year, s.season_label, p.player_id, p.player_name;

-- -----------------------------------------------------------------------------
-- 3. Career Bowling KPIs View
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_CAREER_BOWLING_KPI AS
SELECT
    p.player_id,
    p.player_name,
    COUNT(w.bowling_inning_id)                                                  AS innings_bowled,
    SUM(w.legal_balls_bowled)                                                   AS legal_balls_bowled,
    TRUNC(SUM(w.legal_balls_bowled) / 6)
        + MOD(SUM(w.legal_balls_bowled), 6) / 10.0                              AS overs_bowled,
    SUM(w.runs_conceded)                                                        AS runs_conceded,
    SUM(w.wickets_taken)                                                        AS total_wickets,
    SUM(w.dot_balls_bowled)                                                     AS dot_balls_bowled,
    SUM(w.wides_bowled)                                                         AS wides_bowled,
    SUM(w.noballs_bowled)                                                       AS noballs_bowled,
    SUM(w.is_four_wicket_haul)                                                  AS four_wicket_hauls,
    SUM(w.is_five_wicket_haul)                                                  AS five_wicket_hauls,
    ROUND(SUM(w.runs_conceded) / NULLIF(SUM(w.wickets_taken), 0), 2)            AS bowling_average,
    ROUND((SUM(w.runs_conceded) * 6.0) / NULLIF(SUM(w.legal_balls_bowled), 0), 2) AS economy_rate,
    ROUND(SUM(w.legal_balls_bowled) / NULLIF(SUM(w.wickets_taken), 0), 2)       AS bowling_strike_rate,
    ROUND((SUM(w.dot_balls_bowled) * 100.0) / NULLIF(SUM(w.legal_balls_bowled), 0), 2) AS dot_ball_pct,
    RANK()       OVER (ORDER BY SUM(w.wickets_taken) DESC)                      AS wickets_comp_rank,
    DENSE_RANK() OVER (ORDER BY SUM(w.wickets_taken) DESC)                      AS wickets_dense_rank
FROM FACT_BOWLING_INNINGS w
JOIN DIM_PLAYER p ON w.player_id = p.player_id
GROUP BY p.player_id, p.player_name;

-- -----------------------------------------------------------------------------
-- 4. Season-Wise Bowling KPIs View (Supports Purple Cap & Economy Analysis)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_SEASON_BOWLING_KPI AS
SELECT
    s.season_id,
    s.season_year,
    s.season_label,
    p.player_id,
    p.player_name,
    COUNT(w.bowling_inning_id)                                                  AS innings_bowled,
    SUM(w.legal_balls_bowled)                                                   AS legal_balls_bowled,
    TRUNC(SUM(w.legal_balls_bowled) / 6)
        + MOD(SUM(w.legal_balls_bowled), 6) / 10.0                              AS overs_bowled,
    SUM(w.runs_conceded)                                                        AS runs_conceded,
    SUM(w.wickets_taken)                                                        AS total_wickets,
    ROUND(SUM(w.runs_conceded) / NULLIF(SUM(w.wickets_taken), 0), 2)            AS bowling_average,
    ROUND((SUM(w.runs_conceded) * 6.0) / NULLIF(SUM(w.legal_balls_bowled), 0), 2) AS economy_rate,
    ROUND(SUM(w.legal_balls_bowled) / NULLIF(SUM(w.wickets_taken), 0), 2)       AS bowling_strike_rate,
    DENSE_RANK() OVER (PARTITION BY s.season_year ORDER BY SUM(w.wickets_taken) DESC) AS season_wickets_dense_rank
FROM FACT_BOWLING_INNINGS w
JOIN DIM_SEASON s ON w.season_id = s.season_id
JOIN DIM_PLAYER p ON w.player_id = p.player_id
GROUP BY s.season_id, s.season_year, s.season_label, p.player_id, p.player_name;

-- -----------------------------------------------------------------------------
-- 5. Team & Season Performance View
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_TEAM_SEASON_PERFORMANCE AS
SELECT
    s.season_year,
    t.team_id,
    t.team_name,
    t.team_short_code,
    COUNT(m.match_id)                                                           AS matches_played,
    SUM(CASE WHEN m.winner_id = t.team_id THEN 1 ELSE 0 END)                    AS matches_won,
    SUM(CASE WHEN m.winner_id IS NOT NULL AND m.winner_id <> t.team_id THEN 1 ELSE 0 END) AS matches_lost,
    SUM(CASE WHEN m.winner_id IS NULL THEN 1 ELSE 0 END)                        AS no_result_matches,
    ROUND((SUM(CASE WHEN m.winner_id = t.team_id THEN 1 ELSE 0 END) * 100.0)
          / NULLIF(SUM(CASE WHEN m.winner_id IS NOT NULL THEN 1 ELSE 0 END), 0), 2) AS win_pct
FROM DIM_TEAM t
JOIN DIM_MATCH m ON (t.team_id = m.team1_id OR t.team_id = m.team2_id)
JOIN DIM_SEASON s ON m.season_id = s.season_id
GROUP BY s.season_year, t.team_id, t.team_name, t.team_short_code;

-- -----------------------------------------------------------------------------
-- 6. Enriched Match Summary View (For Drill-Through & Venue Analysis)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_MATCH_SUMMARY_ENRICHED AS
SELECT
    m.match_id,
    s.season_year,
    m.match_date,
    m.match_type,
    v.venue_name,
    v.city,
    t1.team_name     AS team1_name,
    t2.team_name     AS team2_name,
    tw.team_name     AS toss_winner_name,
    m.toss_decision,
    w.team_name      AS winner_name,
    m.result,
    m.result_margin,
    pm.player_name   AS player_of_match_name,
    m.is_super_over_match,
    m.method
FROM DIM_MATCH m
JOIN DIM_SEASON s ON m.season_id = s.season_id
JOIN DIM_VENUE  v ON m.venue_id  = v.venue_id
JOIN DIM_TEAM  t1 ON m.team1_id  = t1.team_id
JOIN DIM_TEAM  t2 ON m.team2_id  = t2.team_id
LEFT JOIN DIM_TEAM   tw ON m.toss_winner_id     = tw.team_id
LEFT JOIN DIM_TEAM    w ON m.winner_id          = w.team_id
LEFT JOIN DIM_PLAYER pm ON m.player_of_match_id = pm.player_id;
