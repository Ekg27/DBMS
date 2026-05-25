

ALTER TRIGGER trg_update_points   DISABLE;
ALTER TRIGGER trg_ranking_history DISABLE;


DELETE FROM RANKING_HISTORY;
DELETE FROM MATCH_RESULTS;
UPDATE POINTS_TABLE SET
    matches_played = 0,
    won            = 0,
    lost           = 0,
    no_result      = 0,
    points         = 0,
    nrr            = 0.000,
    last_updated   = SYSDATE;
COMMIT;


SELECT COUNT(*) AS match_results_count   FROM MATCH_RESULTS;
SELECT COUNT(*) AS ranking_history_count FROM RANKING_HISTORY;
SELECT SUM(points) AS total_points       FROM POINTS_TABLE;


ALTER TRIGGER trg_update_points   ENABLE;
ALTER TRIGGER trg_ranking_history ENABLE;


SET SERVEROUTPUT ON;


EXEC sp_record_result(1,  1,  '6 wickets', 'Wickets');
EXEC sp_record_result(2,  3,  '20 runs',   'Runs');
EXEC sp_record_result(3,  6,  '4 wickets', 'Wickets');
EXEC sp_record_result(4,  8,  '15 runs',   'Runs');
EXEC sp_record_result(5,  9,  '7 wickets', 'Wickets');
EXEC sp_record_result(6,  2,  '30 runs',   'Runs');
EXEC sp_record_result(7,  4,  '5 wickets', 'Wickets');
EXEC sp_record_result(8,  6,  '12 runs',   'Runs');
EXEC sp_record_result(9,  9,  '3 wickets', 'Wickets');
EXEC sp_record_result(10, 1,  '25 runs',   'Runs');


EXEC sp_show_leaderboard;

SELECT 
    mr.match_id,
    mr.result_seq,
    t1.team_name  AS team1,
    t2.team_name  AS team2,
    tw.team_name  AS winner,
    mr.margin,
    mr.method
FROM MATCH_RESULTS mr
JOIN MATCHES m  ON mr.match_id        = m.match_id
JOIN TEAMS   t1 ON m.team1_id         = t1.team_id
JOIN TEAMS   t2 ON m.team2_id         = t2.team_id
JOIN TEAMS   tw ON mr.winning_team_id = tw.team_id
ORDER BY mr.match_id;


SELECT 
    t.team_name,
    pt.season,
    pt.matches_played,
    pt.won,
    pt.lost,
    pt.no_result,
    pt.points,
    pt.nrr
FROM POINTS_TABLE pt
JOIN TEAMS t ON pt.team_id = t.team_id
ORDER BY pt.points DESC, pt.won DESC;


SELECT 
    t.team_name,
    rh.season,
    rh.old_rank        AS old_points,
    rh.new_rank        AS new_points,
    rh.points_at_time,
    rh.changed_at
FROM RANKING_HISTORY rh
JOIN TEAMS t ON rh.team_id = t.team_id
ORDER BY rh.changed_at, t.team_name;