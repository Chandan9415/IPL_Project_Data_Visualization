-- =============================================================================
-- IPL Cricket Player Performance Dashboard - Oracle Data Loading & Validation
-- Target RDBMS: Oracle Database 19c / 21c XE (SQL*Plus / SQL Developer)
-- Prerequisite: Run 01_create_tables.sql first, and ensure processed CSVs exist
--               in data/processed/.
-- =============================================================================
-- LOADING METHOD A (Recommended for Oracle 21c XE): Oracle External Tables
-- Replace the directory path below with your local path to data/processed/
-- (Grant CREATE ANY DIRECTORY privilege if running as a non-PDB/SYS user).
-- =============================================================================

CREATE OR REPLACE DIRECTORY IPL_CSV_DIR
    AS 'C:\Users\nikhi\.gemini\antigravity\scratch\IPL-Cricket-Performance-Dashboard\data\processed';

-- Clean up staging external tables if re-running
BEGIN
    FOR ext IN (
        SELECT table_name FROM user_tables WHERE table_name LIKE 'EXT\_%' ESCAPE '\'
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || ext.table_name || ' PURGE';
    END LOOP;
END;
/

-- -----------------------------------------------------------------------------
-- 1. External Staging Tables (Skip 1 header row; handle quoted CSV fields)
-- -----------------------------------------------------------------------------
CREATE TABLE EXT_DIM_SEASON (
    season_id    NUMBER(4),
    season_year  NUMBER(4),
    season_label VARCHAR2(20)
)
ORGANIZATION EXTERNAL (
    TYPE ORACLE_LOADER
    DEFAULT DIRECTORY IPL_CSV_DIR
    ACCESS PARAMETERS (
        RECORDS DELIMITED BY NEWLINE
        SKIP 1
        FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
        MISSING FIELD VALUES ARE NULL
    )
    LOCATION ('dim_season.csv')
)
REJECT LIMIT UNLIMITED;

CREATE TABLE EXT_DIM_TEAM (
    team_id         NUMBER(4),
    team_name       VARCHAR2(80),
    team_short_code VARCHAR2(10)
)
ORGANIZATION EXTERNAL (
    TYPE ORACLE_LOADER
    DEFAULT DIRECTORY IPL_CSV_DIR
    ACCESS PARAMETERS (
        RECORDS DELIMITED BY NEWLINE
        SKIP 1
        FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
        MISSING FIELD VALUES ARE NULL
    )
    LOCATION ('dim_team.csv')
)
REJECT LIMIT UNLIMITED;

CREATE TABLE EXT_DIM_VENUE (
    venue_id   NUMBER(4),
    venue_name VARCHAR2(150),
    city       VARCHAR2(80)
)
ORGANIZATION EXTERNAL (
    TYPE ORACLE_LOADER
    DEFAULT DIRECTORY IPL_CSV_DIR
    ACCESS PARAMETERS (
        RECORDS DELIMITED BY NEWLINE
        SKIP 1
        FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
        MISSING FIELD VALUES ARE NULL
    )
    LOCATION ('dim_venue.csv')
)
REJECT LIMIT UNLIMITED;

CREATE TABLE EXT_DIM_PLAYER (
    player_id             NUMBER(6),
    player_name           VARCHAR2(100),
    primary_role_inferred VARCHAR2(30)
)
ORGANIZATION EXTERNAL (
    TYPE ORACLE_LOADER
    DEFAULT DIRECTORY IPL_CSV_DIR
    ACCESS PARAMETERS (
        RECORDS DELIMITED BY NEWLINE
        SKIP 1
        FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
        MISSING FIELD VALUES ARE NULL
    )
    LOCATION ('dim_player.csv')
)
REJECT LIMIT UNLIMITED;

CREATE TABLE EXT_DIM_MATCH (
    match_id            NUMBER(10),
    season_id           NUMBER(4),
    venue_id            NUMBER(4),
    match_date_str      VARCHAR2(20),
    match_type          VARCHAR2(40),
    team1_id            NUMBER(4),
    team2_id            NUMBER(4),
    toss_winner_id      NUMBER(4),
    toss_decision       VARCHAR2(10),
    winner_id           NUMBER(4),
    result              VARCHAR2(20),
    result_margin       NUMBER(5),
    player_of_match_id  NUMBER(6),
    is_super_over_match NUMBER(1),
    method              VARCHAR2(20)
)
ORGANIZATION EXTERNAL (
    TYPE ORACLE_LOADER
    DEFAULT DIRECTORY IPL_CSV_DIR
    ACCESS PARAMETERS (
        RECORDS DELIMITED BY NEWLINE
        SKIP 1
        FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
        MISSING FIELD VALUES ARE NULL
    )
    LOCATION ('dim_match.csv')
)
REJECT LIMIT UNLIMITED;

CREATE TABLE EXT_FACT_BATTING (
    batting_inning_id NUMBER(10),
    match_id          NUMBER(10),
    season_id         NUMBER(4),
    inning            NUMBER(1),
    player_id         NUMBER(6),
    team_id           NUMBER(4),
    opponent_team_id  NUMBER(4),
    runs_scored       NUMBER(4),
    balls_faced       NUMBER(4),
    fours             NUMBER(3),
    sixes             NUMBER(3),
    dot_balls_faced   NUMBER(4),
    is_dismissed      NUMBER(1),
    is_not_out        NUMBER(1),
    is_fifty          NUMBER(1),
    is_hundred        NUMBER(1),
    dismissal_kind    VARCHAR2(40),
    bowler_id         NUMBER(6)
)
ORGANIZATION EXTERNAL (
    TYPE ORACLE_LOADER
    DEFAULT DIRECTORY IPL_CSV_DIR
    ACCESS PARAMETERS (
        RECORDS DELIMITED BY NEWLINE
        SKIP 1
        FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
        MISSING FIELD VALUES ARE NULL
    )
    LOCATION ('fact_batting_innings.csv')
)
REJECT LIMIT UNLIMITED;

CREATE TABLE EXT_FACT_BOWLING (
    bowling_inning_id   NUMBER(10),
    match_id            NUMBER(10),
    season_id           NUMBER(4),
    inning              NUMBER(1),
    player_id           NUMBER(6),
    team_id             NUMBER(4),
    opponent_team_id    NUMBER(4),
    legal_balls_bowled  NUMBER(4),
    runs_conceded       NUMBER(4),
    wickets_taken       NUMBER(2),
    dot_balls_bowled    NUMBER(4),
    wides_bowled        NUMBER(3),
    noballs_bowled      NUMBER(3),
    fours_conceded      NUMBER(3),
    sixes_conceded      NUMBER(3),
    is_four_wicket_haul NUMBER(1),
    is_five_wicket_haul NUMBER(1)
)
ORGANIZATION EXTERNAL (
    TYPE ORACLE_LOADER
    DEFAULT DIRECTORY IPL_CSV_DIR
    ACCESS PARAMETERS (
        RECORDS DELIMITED BY NEWLINE
        SKIP 1
        FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
        MISSING FIELD VALUES ARE NULL
    )
    LOCATION ('fact_bowling_innings.csv')
)
REJECT LIMIT UNLIMITED;

-- -----------------------------------------------------------------------------
-- 2. Load Star Schema Tables in Parent -> Child Order
-- -----------------------------------------------------------------------------
DELETE FROM FACT_BOWLING_INNINGS;
DELETE FROM FACT_BATTING_INNINGS;
DELETE FROM DIM_MATCH;
DELETE FROM DIM_PLAYER;
DELETE FROM DIM_VENUE;
DELETE FROM DIM_TEAM;
DELETE FROM DIM_SEASON;

INSERT INTO DIM_SEASON (season_id, season_year, season_label)
SELECT season_id, season_year, season_label FROM EXT_DIM_SEASON;

INSERT INTO DIM_TEAM (team_id, team_name, team_short_code)
SELECT team_id, team_name, team_short_code FROM EXT_DIM_TEAM;

INSERT INTO DIM_VENUE (venue_id, venue_name, city)
SELECT venue_id, venue_name, city FROM EXT_DIM_VENUE;

INSERT INTO DIM_PLAYER (player_id, player_name, primary_role_inferred)
SELECT player_id, player_name, primary_role_inferred FROM EXT_DIM_PLAYER;

INSERT INTO DIM_MATCH (
    match_id, season_id, venue_id, match_date, match_type,
    team1_id, team2_id, toss_winner_id, toss_decision,
    winner_id, result, result_margin, player_of_match_id,
    is_super_over_match, method
)
SELECT
    match_id, season_id, venue_id,
    TO_DATE(match_date_str, 'YYYY-MM-DD'),
    match_type,
    team1_id, team2_id, toss_winner_id, toss_decision,
    winner_id, result, result_margin, player_of_match_id,
    is_super_over_match, method
FROM EXT_DIM_MATCH;

INSERT INTO FACT_BATTING_INNINGS (
    batting_inning_id, match_id, season_id, inning, player_id,
    team_id, opponent_team_id, runs_scored, balls_faced, fours, sixes,
    dot_balls_faced, is_dismissed, is_not_out, is_fifty, is_hundred,
    dismissal_kind, bowler_id
)
SELECT
    batting_inning_id, match_id, season_id, inning, player_id,
    team_id, opponent_team_id, runs_scored, balls_faced, fours, sixes,
    dot_balls_faced, is_dismissed, is_not_out, is_fifty, is_hundred,
    dismissal_kind, bowler_id
FROM EXT_FACT_BATTING;

INSERT INTO FACT_BOWLING_INNINGS (
    bowling_inning_id, match_id, season_id, inning, player_id,
    team_id, opponent_team_id, legal_balls_bowled, runs_conceded,
    wickets_taken, dot_balls_bowled, wides_bowled, noballs_bowled,
    fours_conceded, sixes_conceded, is_four_wicket_haul, is_five_wicket_haul
)
SELECT
    bowling_inning_id, match_id, season_id, inning, player_id,
    team_id, opponent_team_id, legal_balls_bowled, runs_conceded,
    wickets_taken, dot_balls_bowled, wides_bowled, noballs_bowled,
    fours_conceded, sixes_conceded, is_four_wicket_haul, is_five_wicket_haul
FROM EXT_FACT_BOWLING;

COMMIT;

-- -----------------------------------------------------------------------------
-- 3. Post-Load Validation Queries (Expected Row Counts Checked)
-- -----------------------------------------------------------------------------
SELECT 'DIM_SEASON'           AS table_name, COUNT(*) AS row_count FROM DIM_SEASON           UNION ALL
SELECT 'DIM_TEAM',                           COUNT(*)              FROM DIM_TEAM             UNION ALL
SELECT 'DIM_VENUE',                          COUNT(*)              FROM DIM_VENUE            UNION ALL
SELECT 'DIM_PLAYER',                         COUNT(*)              FROM DIM_PLAYER           UNION ALL
SELECT 'DIM_MATCH',                          COUNT(*)              FROM DIM_MATCH            UNION ALL
SELECT 'FACT_BATTING_INNINGS',               COUNT(*)              FROM FACT_BATTING_INNINGS UNION ALL
SELECT 'FACT_BOWLING_INNINGS',               COUNT(*)              FROM FACT_BOWLING_INNINGS;

-- Check for any flag integrity violations (expected 0 rows)
SELECT COUNT(*) AS flag_mismatch_count
FROM FACT_BATTING_INNINGS
WHERE is_dismissed + is_not_out <> 1;

-- =============================================================================
-- LOADING METHOD B (Alternative: Oracle SQL Developer GUI Import)
-- If using Oracle SQL Developer or Oracle Live SQL without OS directory access:
--   1. Right-click each table in Connections -> Import Data...
--   2. Load in parent-to-child order:
--      DIM_SEASON -> DIM_TEAM -> DIM_VENUE -> DIM_PLAYER -> DIM_MATCH ->
--      FACT_BATTING_INNINGS -> FACT_BOWLING_INNINGS.
--   3. For DIM_MATCH.match_date, set Date Format = YYYY-MM-DD.
-- =============================================================================
