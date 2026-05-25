CREATE OR REPLACE PROCEDURE sp_record_result (
    p_match_id        IN NUMBER,
    p_winning_team_id IN NUMBER,
    p_margin          IN VARCHAR2,
    p_method          IN VARCHAR2
) AS
    v_count        NUMBER;
    v_status       VARCHAR2(20);
    v_team1_id     NUMBER;
    v_team2_id     NUMBER;
    v_loser_id     NUMBER;
    v_margin_num   NUMBER;
    v_winner_nrr   NUMBER;
    v_loser_nrr    NUMBER;
    v_season       VARCHAR2(20);
BEGIN
    -- CHECK 1: Match must exist
    SELECT COUNT(*) INTO v_count
    FROM MATCHES WHERE match_id = p_match_id;

    IF v_count = 0 THEN
        DBMS_OUTPUT.PUT_LINE('ERROR: Match ID ' || p_match_id || ' does not exist.');
        RETURN;
    END IF;

    -- CHECK 2: Result must not already be recorded
    SELECT COUNT(*) INTO v_count
    FROM MATCH_RESULTS WHERE match_id = p_match_id AND result_seq = 1;

    IF v_count > 0 THEN
        DBMS_OUTPUT.PUT_LINE('ERROR: Result for Match ID ' || p_match_id || ' already recorded.');
        RETURN;
    END IF;

    -- CHECK 3: Match status must be 'Completed'
    SELECT status, team1_id, team2_id, season
    INTO v_status, v_team1_id, v_team2_id, v_season
    FROM MATCHES WHERE match_id = p_match_id;

    IF v_status != 'Completed' THEN
        DBMS_OUTPUT.PUT_LINE('ERROR: Match is not marked as Completed.');
        RETURN;
    END IF;

    -- CHECK 4: Winning team must be part of this match
    IF p_method != 'No Result' THEN
        IF p_winning_team_id != v_team1_id AND p_winning_team_id != v_team2_id THEN
            DBMS_OUTPUT.PUT_LINE('ERROR: Winning team is not part of this match.');
            RETURN;
        END IF;
    END IF;

    -- Determine the loser
    IF p_winning_team_id = v_team1_id THEN
        v_loser_id := v_team2_id;
    ELSE
        v_loser_id := v_team1_id;
    END IF;

    -- Calculate NRR adjustment
    IF p_method = 'No Result' THEN
        v_winner_nrr := 0; v_loser_nrr := 0;

    ELSIF p_method = 'Wickets' OR p_method = 'Super Over' THEN
        v_margin_num :=  TO_NUMBER(REGEXP_SUBSTR(p_margin, '^\d+'));
        v_winner_nrr :=  ROUND(v_margin_num * 0.01, 3);
        v_loser_nrr  := -ROUND(v_margin_num * 0.01, 3);

    ELSIF p_method = 'Runs' THEN
        v_margin_num :=  TO_NUMBER(REGEXP_SUBSTR(p_margin, '^\d+'));
        v_winner_nrr :=  ROUND(v_margin_num * 0.001, 3);
        v_loser_nrr  := -ROUND(v_margin_num * 0.001, 3);

    ELSE
        v_winner_nrr := 0; v_loser_nrr := 0;
    END IF;

    -- Insert result using composite PK (no seq_result needed)
    INSERT INTO MATCH_RESULTS (match_id, result_seq, winning_team_id, margin, method, recorded_at)
    VALUES (p_match_id, 1, p_winning_team_id, p_margin, p_method, SYSDATE);

    -- Update NRR using composite PK (team_id + season)
    IF p_method != 'No Result' THEN
        UPDATE POINTS_TABLE
        SET nrr = ROUND(nrr + v_winner_nrr, 3)
        WHERE team_id = p_winning_team_id AND season = v_season;

        UPDATE POINTS_TABLE
        SET nrr = ROUND(nrr + v_loser_nrr, 3)
        WHERE team_id = v_loser_id AND season = v_season;
    END IF;

    COMMIT;
    DBMS_OUTPUT.PUT_LINE('SUCCESS: Match result recorded. Points and NRR updated.');

EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK;
        DBMS_OUTPUT.PUT_LINE('ERROR: ' || SQLERRM);
END;
/


CREATE OR REPLACE PROCEDURE sp_show_leaderboard AS
    CURSOR c_leaderboard IS
        SELECT
            ROW_NUMBER() OVER (ORDER BY pt.points DESC, pt.won DESC) AS position,
            t.team_name,
            pt.matches_played,
            pt.won,
            pt.lost,
            pt.no_result,
            pt.points,
            pt.nrr
        FROM POINTS_TABLE pt
        JOIN TEAMS t ON pt.team_id = t.team_id
        WHERE pt.season = 'IPL 2025'      -- filter by season (part of composite PK)
        ORDER BY pt.points DESC, pt.won DESC;
BEGIN
    DBMS_OUTPUT.PUT_LINE('==================== IPL POINTS TABLE ====================');
    DBMS_OUTPUT.PUT_LINE('Pos | Team                        | MP | W | L | NR | Pts | NRR');
    DBMS_OUTPUT.PUT_LINE('----------------------------------------------------------');

    FOR rec IN c_leaderboard LOOP
        DBMS_OUTPUT.PUT_LINE(
            RPAD(rec.position,       4)  || '| ' ||
            RPAD(rec.team_name,      28) || '| ' ||
            RPAD(rec.matches_played, 3)  || '| ' ||
            RPAD(rec.won,            2)  || '| ' ||
            RPAD(rec.lost,           2)  || '| ' ||
            RPAD(rec.no_result,      3)  || '| ' ||
            RPAD(rec.points,         4)  || '| ' ||
            rec.nrr
        );
    END LOOP;

    DBMS_OUTPUT.PUT_LINE('==========================================================');
END;
/