-- =============================================================================
-- IPL Cricket Player Performance Dashboard - Oracle SQL DDL (Phase 6)
-- Target RDBMS: Oracle Database 19c / 21c XE / Oracle Live SQL
-- Schema: Match-Inning-Player Star Schema (5 Dimensions + 2 Fact Tables)
-- =============================================================================

-- Clean teardown in reverse dependency order (safe re-runnable block)
BEGIN
    FOR t IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN (
            'FACT_BOWLING_INNINGS',
            'FACT_BATTING_INNINGS',
            'DIM_MATCH',
            'DIM_PLAYER',
            'DIM_VENUE',
            'DIM_TEAM',
            'DIM_SEASON',
            'DQ_BALL_ANOMALIES'
        )
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS PURGE';
    END LOOP;
END;
/

-- -----------------------------------------------------------------------------
-- 1. DIM_SEASON
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_SEASON (
    season_id       NUMBER(4)       NOT NULL,
    season_year     NUMBER(4)       NOT NULL,
    season_label    VARCHAR2(20)    NOT NULL,
    CONSTRAINT pk_dim_season PRIMARY KEY (season_id),
    CONSTRAINT uq_dim_season_year UNIQUE (season_year),
    CONSTRAINT chk_season_year CHECK (season_year BETWEEN 2008 AND 2035)
);

-- -----------------------------------------------------------------------------
-- 2. DIM_TEAM
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_TEAM (
    team_id         NUMBER(4)       NOT NULL,
    team_name       VARCHAR2(80)    NOT NULL,
    team_short_code VARCHAR2(10)    NOT NULL,
    CONSTRAINT pk_dim_team PRIMARY KEY (team_id),
    CONSTRAINT uq_dim_team_name UNIQUE (team_name)
);

-- -----------------------------------------------------------------------------
-- 3. DIM_VENUE
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_VENUE (
    venue_id        NUMBER(4)       NOT NULL,
    venue_name      VARCHAR2(150)   NOT NULL,
    city            VARCHAR2(80)    NULL,
    CONSTRAINT pk_dim_venue PRIMARY KEY (venue_id),
    CONSTRAINT uq_dim_venue_name UNIQUE (venue_name)
);

-- -----------------------------------------------------------------------------
-- 4. DIM_PLAYER
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_PLAYER (
    player_id               NUMBER(6)       NOT NULL,
    player_name             VARCHAR2(100)   NOT NULL,
    primary_role_inferred   VARCHAR2(30)    NOT NULL,
    CONSTRAINT pk_dim_player PRIMARY KEY (player_id),
    CONSTRAINT uq_dim_player_name UNIQUE (player_name),
    CONSTRAINT chk_player_role CHECK (
        primary_role_inferred IN ('Batter', 'Bowler', 'All-Rounder', 'Squad/Fielder')
    )
);

-- -----------------------------------------------------------------------------
-- 5. DIM_MATCH
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_MATCH (
    match_id            NUMBER(10)      NOT NULL,
    season_id           NUMBER(4)       NOT NULL,
    venue_id            NUMBER(4)       NOT NULL,
    match_date          DATE            NOT NULL,
    match_type          VARCHAR2(40)    DEFAULT 'League' NOT NULL,
    team1_id            NUMBER(4)       NOT NULL,
    team2_id            NUMBER(4)       NOT NULL,
    toss_winner_id      NUMBER(4)       NULL,
    toss_decision       VARCHAR2(10)    NULL,
    winner_id           NUMBER(4)       NULL,
    result              VARCHAR2(20)    NOT NULL,
    result_margin       NUMBER(5)       NULL,
    player_of_match_id  NUMBER(6)       NULL,
    is_super_over_match NUMBER(1)       DEFAULT 0 NOT NULL,
    method              VARCHAR2(20)    NULL,
    CONSTRAINT pk_dim_match PRIMARY KEY (match_id),
    CONSTRAINT fk_match_season FOREIGN KEY (season_id) REFERENCES DIM_SEASON (season_id),
    CONSTRAINT fk_match_venue  FOREIGN KEY (venue_id)  REFERENCES DIM_VENUE  (venue_id),
    CONSTRAINT fk_match_team1  FOREIGN KEY (team1_id)  REFERENCES DIM_TEAM   (team_id),
    CONSTRAINT fk_match_team2  FOREIGN KEY (team2_id)  REFERENCES DIM_TEAM   (team_id),
    CONSTRAINT fk_match_toss   FOREIGN KEY (toss_winner_id) REFERENCES DIM_TEAM (team_id),
    CONSTRAINT fk_match_winner FOREIGN KEY (winner_id) REFERENCES DIM_TEAM   (team_id),
    CONSTRAINT fk_match_potm   FOREIGN KEY (player_of_match_id) REFERENCES DIM_PLAYER (player_id),
    CONSTRAINT chk_match_super_over CHECK (is_super_over_match IN (0, 1))
);

-- -----------------------------------------------------------------------------
-- 6. FACT_BATTING_INNINGS (Grain: 1 row per Match + Inning + Batter)
-- -----------------------------------------------------------------------------
CREATE TABLE FACT_BATTING_INNINGS (
    batting_inning_id   NUMBER(10)      NOT NULL,
    match_id            NUMBER(10)      NOT NULL,
    season_id           NUMBER(4)       NOT NULL,
    inning              NUMBER(1)       NOT NULL,
    player_id           NUMBER(6)       NOT NULL,
    team_id             NUMBER(4)       NOT NULL,
    opponent_team_id    NUMBER(4)       NOT NULL,
    runs_scored         NUMBER(4)       DEFAULT 0 NOT NULL,
    balls_faced         NUMBER(4)       DEFAULT 0 NOT NULL,
    fours               NUMBER(3)       DEFAULT 0 NOT NULL,
    sixes               NUMBER(3)       DEFAULT 0 NOT NULL,
    dot_balls_faced     NUMBER(4)       DEFAULT 0 NOT NULL,
    is_dismissed        NUMBER(1)       DEFAULT 0 NOT NULL,
    is_not_out          NUMBER(1)       DEFAULT 1 NOT NULL,
    is_fifty            NUMBER(1)       DEFAULT 0 NOT NULL,
    is_hundred          NUMBER(1)       DEFAULT 0 NOT NULL,
    dismissal_kind      VARCHAR2(40)    NULL,
    bowler_id           NUMBER(6)       NULL,
    CONSTRAINT pk_fact_batting PRIMARY KEY (batting_inning_id),
    CONSTRAINT uq_fact_bat_grain UNIQUE (match_id, inning, player_id),
    CONSTRAINT fk_bat_match    FOREIGN KEY (match_id)         REFERENCES DIM_MATCH  (match_id),
    CONSTRAINT fk_bat_season   FOREIGN KEY (season_id)        REFERENCES DIM_SEASON (season_id),
    CONSTRAINT fk_bat_player   FOREIGN KEY (player_id)        REFERENCES DIM_PLAYER (player_id),
    CONSTRAINT fk_bat_team     FOREIGN KEY (team_id)          REFERENCES DIM_TEAM   (team_id),
    CONSTRAINT fk_bat_opp      FOREIGN KEY (opponent_team_id) REFERENCES DIM_TEAM   (team_id),
    CONSTRAINT fk_bat_bowler   FOREIGN KEY (bowler_id)        REFERENCES DIM_PLAYER (player_id),
    CONSTRAINT chk_bat_inning  CHECK (inning IN (1, 2)),
    CONSTRAINT chk_bat_nonneg  CHECK (runs_scored >= 0 AND balls_faced >= 0 AND fours >= 0 AND sixes >= 0),
    CONSTRAINT chk_bat_flags   CHECK (is_dismissed IN (0, 1) AND is_not_out IN (0, 1) AND (is_dismissed + is_not_out = 1))
);

-- -----------------------------------------------------------------------------
-- 7. FACT_BOWLING_INNINGS (Grain: 1 row per Match + Inning + Bowler)
-- -----------------------------------------------------------------------------
CREATE TABLE FACT_BOWLING_INNINGS (
    bowling_inning_id   NUMBER(10)      NOT NULL,
    match_id            NUMBER(10)      NOT NULL,
    season_id           NUMBER(4)       NOT NULL,
    inning              NUMBER(1)       NOT NULL,
    player_id           NUMBER(6)       NOT NULL,
    team_id             NUMBER(4)       NOT NULL,
    opponent_team_id    NUMBER(4)       NOT NULL,
    legal_balls_bowled  NUMBER(4)       DEFAULT 0 NOT NULL,
    runs_conceded       NUMBER(4)       DEFAULT 0 NOT NULL,
    wickets_taken       NUMBER(2)       DEFAULT 0 NOT NULL,
    dot_balls_bowled    NUMBER(4)       DEFAULT 0 NOT NULL,
    wides_bowled        NUMBER(3)       DEFAULT 0 NOT NULL,
    noballs_bowled      NUMBER(3)       DEFAULT 0 NOT NULL,
    fours_conceded      NUMBER(3)       DEFAULT 0 NOT NULL,
    sixes_conceded      NUMBER(3)       DEFAULT 0 NOT NULL,
    is_four_wicket_haul NUMBER(1)       DEFAULT 0 NOT NULL,
    is_five_wicket_haul NUMBER(1)       DEFAULT 0 NOT NULL,
    CONSTRAINT pk_fact_bowling PRIMARY KEY (bowling_inning_id),
    CONSTRAINT uq_fact_bowl_grain UNIQUE (match_id, inning, player_id),
    CONSTRAINT fk_bowl_match   FOREIGN KEY (match_id)         REFERENCES DIM_MATCH  (match_id),
    CONSTRAINT fk_bowl_season  FOREIGN KEY (season_id)        REFERENCES DIM_SEASON (season_id),
    CONSTRAINT fk_bowl_player  FOREIGN KEY (player_id)        REFERENCES DIM_PLAYER (player_id),
    CONSTRAINT fk_bowl_team    FOREIGN KEY (team_id)          REFERENCES DIM_TEAM   (team_id),
    CONSTRAINT fk_bowl_opp     FOREIGN KEY (opponent_team_id) REFERENCES DIM_TEAM   (team_id),
    CONSTRAINT chk_bowl_inning CHECK (inning IN (1, 2)),
    CONSTRAINT chk_bowl_nonneg CHECK (legal_balls_bowled >= 0 AND runs_conceded >= 0 AND wickets_taken >= 0)
);

-- -----------------------------------------------------------------------------
-- 8. DQ_BALL_ANOMALIES (Audit table for Test Case 3: Missing / Invalid Balls)
-- -----------------------------------------------------------------------------
CREATE TABLE DQ_BALL_ANOMALIES (
    anomaly_id          NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    match_id            NUMBER(10)      NULL,
    inning              NUMBER(2)       NULL,
    over_num            NUMBER(4)       NULL,
    ball_num            NUMBER(4)       NULL,
    batter_name         VARCHAR2(100)   NULL,
    bowler_name         VARCHAR2(100)   NULL,
    anomaly_reason      VARCHAR2(200)   NOT NULL,
    detected_at         TIMESTAMP       DEFAULT CURRENT_TIMESTAMP NOT NULL
);

-- Performance indexes for analytical joins & Power BI filters
CREATE INDEX idx_bat_season_player  ON FACT_BATTING_INNINGS (season_id, player_id);
CREATE INDEX idx_bat_team           ON FACT_BATTING_INNINGS (team_id, opponent_team_id);
CREATE INDEX idx_bowl_season_player ON FACT_BOWLING_INNINGS (season_id, player_id);
CREATE INDEX idx_bowl_team          ON FACT_BOWLING_INNINGS (team_id, opponent_team_id);
CREATE INDEX idx_match_season_venue ON DIM_MATCH (season_id, venue_id);
