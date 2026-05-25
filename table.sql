
CREATE TABLE TEAMS (
    team_id       NUMBER PRIMARY KEY,
    team_name     VARCHAR2(100) NOT NULL,
    city          VARCHAR2(50)  NOT NULL,
    coach         VARCHAR2(100),
    captain       VARCHAR2(100),
    home_ground   VARCHAR2(100),
    created_at    DATE DEFAULT SYSDATE
);

CREATE TABLE VENUES (
    venue_id      NUMBER PRIMARY KEY,
    venue_name    VARCHAR2(100) NOT NULL,
    city          VARCHAR2(50)  NOT NULL,
    capacity      NUMBER
);

CREATE TABLE MATCHES (
    match_id      NUMBER PRIMARY KEY,
    team1_id      NUMBER NOT NULL,
    team2_id      NUMBER NOT NULL,
    venue_id      NUMBER NOT NULL,
    match_date    DATE  NOT NULL,
    season        VARCHAR2(20) DEFAULT 'IPL 2025',
    status        VARCHAR2(20) DEFAULT 'Scheduled'
                  CHECK (status IN ('Scheduled','Completed','No Result','Abandoned')),
    CONSTRAINT fk_match_team1 FOREIGN KEY (team1_id) REFERENCES TEAMS(team_id),
    CONSTRAINT fk_match_team2 FOREIGN KEY (team2_id) REFERENCES TEAMS(team_id),
    CONSTRAINT fk_match_venue FOREIGN KEY (venue_id) REFERENCES VENUES(venue_id),
    CONSTRAINT chk_diff_teams CHECK (team1_id != team2_id)
);

CREATE TABLE PLAYERS (
    player_id     NUMBER PRIMARY KEY,
    player_name   VARCHAR2(100) NOT NULL,
    team_id       NUMBER NOT NULL,
    role          VARCHAR2(50)
                  CHECK (role IN ('Batsman','Bowler','All-Rounder','Wicket-Keeper')),
    nationality   VARCHAR2(50),
    age           NUMBER CHECK (age > 0 AND age < 60),
    joined_date   DATE DEFAULT SYSDATE,
    CONSTRAINT fk_player_team FOREIGN KEY (team_id) REFERENCES TEAMS(team_id)
);


CREATE TABLE MATCH_RESULTS (
    match_id          NUMBER        NOT NULL,   
    result_seq        NUMBER        DEFAULT 1,  
    winning_team_id   NUMBER,
    margin            VARCHAR2(50),
    method            VARCHAR2(30)
                      CHECK (method IN ('Runs','Wickets','Super Over','No Result')),
    recorded_at       DATE DEFAULT SYSDATE,
    CONSTRAINT pk_match_results  PRIMARY KEY (match_id, result_seq),
    CONSTRAINT fk_result_match   FOREIGN KEY (match_id)        REFERENCES MATCHES(match_id) ON DELETE CASCADE,
    CONSTRAINT fk_result_winner  FOREIGN KEY (winning_team_id) REFERENCES TEAMS(team_id)
);


CREATE TABLE POINTS_TABLE (
    team_id        NUMBER        NOT NULL,   
    season         VARCHAR2(20)  NOT NULL,   
    matches_played NUMBER        DEFAULT 0,
    won            NUMBER        DEFAULT 0,
    lost           NUMBER        DEFAULT 0,
    no_result      NUMBER        DEFAULT 0,
    points         NUMBER        DEFAULT 0,
    nrr            NUMBER(6,3)   DEFAULT 0.000,
    last_updated   DATE          DEFAULT SYSDATE,
    CONSTRAINT pk_points_table   PRIMARY KEY (team_id, season),
    CONSTRAINT fk_points_team    FOREIGN KEY (team_id) REFERENCES TEAMS(team_id) ON DELETE CASCADE
);


CREATE TABLE RANKING_HISTORY (
    team_id        NUMBER       NOT NULL,
    season         VARCHAR2(20) NOT NULL,
    changed_at     DATE         NOT NULL,
    change_seq     NUMBER       NOT NULL,   -- added to handle same-second inserts
    old_rank       NUMBER,
    new_rank       NUMBER,
    points_at_time NUMBER,
    CONSTRAINT pk_ranking_history  PRIMARY KEY (team_id, season, changed_at, change_seq),
    CONSTRAINT fk_history_points   FOREIGN KEY (team_id, season)
                                   REFERENCES POINTS_TABLE(team_id, season) ON DELETE CASCADE
);


CREATE SEQUENCE seq_team    START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE seq_player  START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE seq_venue   START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE seq_match   START WITH 1 INCREMENT BY 1;
CREATE SEQUENCE seq_history START WITH 1 INCREMENT BY 1;