CREATE OR REPLACE TRIGGER trg_update_points
AFTER INSERT ON MATCH_RESULTS
FOR EACH ROW
DECLARE
    v_team1_id MATCHES.team1_id%TYPE;
    v_team2_id MATCHES.team2_id%TYPE;
    v_loser_id NUMBER;
    v_season   VARCHAR2(20);
BEGIN
    -- Get both teams and season from the match
    SELECT team1_id, team2_id, season
    INTO v_team1_id, v_team2_id, v_season
    FROM MATCHES
    WHERE match_id = :NEW.match_id;

    -- Determine the loser
    IF :NEW.winning_team_id = v_team1_id THEN
        v_loser_id := v_team2_id;
    ELSE
        v_loser_id := v_team1_id;
    END IF;

    -- Handle No Result: both teams get 1 point
    IF :NEW.method = 'No Result' THEN
        UPDATE POINTS_TABLE
        SET matches_played = matches_played + 1,
            no_result      = no_result + 1,
            points         = points + 1,
            last_updated   = SYSDATE
        WHERE team_id = v_team1_id AND season = v_season;  -- composite PK

        UPDATE POINTS_TABLE
        SET matches_played = matches_played + 1,
            no_result      = no_result + 1,
            points         = points + 1,
            last_updated   = SYSDATE
        WHERE team_id = v_team2_id AND season = v_season;  -- composite PK
    ELSE
        -- Winner: +2 points
        UPDATE POINTS_TABLE
        SET matches_played = matches_played + 1,
            won            = won + 1,
            points         = points + 2,
            last_updated   = SYSDATE
        WHERE team_id = :NEW.winning_team_id AND season = v_season;  -- composite PK

        -- Loser: +0 points
        UPDATE POINTS_TABLE
        SET matches_played = matches_played + 1,
            lost           = lost + 1,
            last_updated   = SYSDATE
        WHERE team_id = v_loser_id AND season = v_season;  -- composite PK
    END IF;
END;
/


CREATE OR REPLACE TRIGGER trg_ranking_history
AFTER UPDATE OF points ON POINTS_TABLE
FOR EACH ROW
BEGIN
    IF :OLD.points != :NEW.points THEN
        INSERT INTO RANKING_HISTORY (team_id, season, changed_at, change_seq, old_rank, new_rank, points_at_time)
        VALUES (
            :NEW.team_id,
            :NEW.season,
            SYSDATE,
            seq_history.NEXTVAL,
            :OLD.points,
            :NEW.points,
            :NEW.points
        );
    END IF;
END;
/