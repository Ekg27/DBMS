from flask import Flask, render_template, request, redirect, url_for, flash
import oracledb

app = Flask(__name__)
app.secret_key = 'ipl_secret_key'

# Map team names exactly as they appear in the database to colors and abbreviations
TEAM_INFO = {
    'Mumbai Indians': {'abbr': 'MI', 'primary': '#005DA0', 'secondary': '#D4AF37', 'city': 'Mumbai'},
    'Chennai Super Kings': {'abbr': 'CSK', 'primary': '#F9CD05', 'secondary': '#0B57B4', 'city': 'Chennai'},
    'Gujarat Titans': {'abbr': 'GT', 'primary': '#1B2133', 'secondary': '#B3A15F', 'city': 'Ahmedabad'},
    'Delhi Capitals': {'abbr': 'DC', 'primary': '#00008B', 'secondary': '#EF1B23', 'city': 'Delhi'},
    'Rajasthan Royals': {'abbr': 'RR', 'primary': '#EA1A85', 'secondary': '#254AA5', 'city': 'Jaipur'},
    'Sunrisers Hyderabad': {'abbr': 'SRH', 'primary': '#FF822A', 'secondary': '#000000', 'city': 'Hyderabad'},
    'Lucknow Super Giants': {'abbr': 'LSG', 'primary': '#A72056', 'secondary': '#0145A6', 'city': 'Lucknow'},
    'Royal Challengers Bengaluru': {'abbr': 'RCB', 'primary': '#EA1A2A', 'secondary': '#2B2A29', 'city': 'Bengaluru'},
    'Kolkata Knight Riders': {'abbr': 'KKR', 'primary': '#3A225D', 'secondary': '#B3A15F', 'city': 'Kolkata'},
    'Punjab Kings': {'abbr': 'PBKS', 'primary': '#ED1B24', 'secondary': '#D7C15A', 'city': 'Mohali'}
}

@app.context_processor
def inject_team_info():
    def render_crest(team_name, size='lg'):
        info = TEAM_INFO.get(team_name, {'abbr': team_name[:3].upper(), 'primary': '#444', 'secondary': '#888'})
        
        if size == 'sm':
            width = "26px"
            height = "26px"
            border = "1.5px"
            font_size = "12px"
        elif size == 'xs': 
            width = "20px"
            height = "20px"
            border = "1px"
            font_size = "9px"
        else:
            width = "38px"
            height = "38px"
            border = "2px"
            font_size = "18px"
            
        html = f"""
        <div class="team-crest" style="background:linear-gradient(135deg, {info['primary']}, var(--bg3)); 
             border: {border} solid {info['secondary']}; 
             width: {width}; height: {height}; border-radius: 50%; 
             display: inline-flex; align-items: center; justify-content: center; 
             flex-shrink: 0; box-shadow: 0 4px 14px rgba(0,0,0,0.4);">
            <span style="color:{info['secondary']}; font-family: 'Teko', sans-serif; 
                  font-size: {font_size}; font-weight: 600; line-height: 1; letter-spacing: 0.5px;">
                {info['abbr']}
            </span>
        </div>
        """
        from markupsafe import Markup
        return Markup(html)

    return dict(TEAM_INFO=TEAM_INFO, render_crest=render_crest)

@app.context_processor
def inject_global_stats():
    conn = get_db_connection()
    if not conn:
        return {}
    cursor = conn.cursor()
    
    stats = {
        'league_leader': None,
        'leader_pts': 0,
        'total_played': 0,
        'total_left': 0,
        'total_teams': 0,
        'total_players': 0
    }
    
    try:
        # League leader
        cursor.execute("""
            SELECT t.team_name, pt.points 
            FROM POINTS_TABLE pt
            JOIN TEAMS t ON pt.team_id = t.team_id
            ORDER BY pt.points DESC, pt.nrr DESC, pt.team_id ASC
            FETCH FIRST 1 ROWS ONLY
        """)
        row = cursor.fetchone()
        if row:
            stats['league_leader'] = row[0]
            stats['leader_pts'] = row[1]
            
        # Matches
        cursor.execute("SELECT COUNT(*) FROM MATCHES WHERE status = 'Completed'")
        stats['total_played'] = cursor.fetchone()[0] or 0
        
        cursor.execute("SELECT COUNT(*) FROM MATCHES WHERE status != 'Completed'")
        stats['total_left'] = cursor.fetchone()[0] or 0
        
        # Teams & Players
        cursor.execute("SELECT COUNT(*) FROM TEAMS")
        stats['total_teams'] = cursor.fetchone()[0] or 0
        
        cursor.execute("SELECT COUNT(*) FROM PLAYERS")
        stats['total_players'] = cursor.fetchone()[0] or 0
        
    except Exception as e:
        print("Error fetching global stats:", str(e))
    finally:
        cursor.close()
        conn.close()
        
    return dict(GLOBAL_STATS=stats)

# =============================================
# DATABASE CONNECTION
# =============================================
def get_db_connection():
    connection = oracledb.connect(
        user="system",
        password="Hiansh@23",
        dsn="localhost:1521/XE"
    )
    return connection

# =============================================
# ROUTE 1: HOME - POINTS TABLE LEADERBOARD
# =============================================
@app.route('/')
def index():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            ROW_NUMBER() OVER (ORDER BY pt.points DESC, pt.won DESC, pt.nrr DESC) AS position,
            t.team_id,
            t.team_name,
            t.city,
            t.captain,
            pt.matches_played,
            pt.won,
            pt.lost,
            pt.no_result,
            pt.points,
            ROUND(pt.nrr, 3) AS nrr
        FROM POINTS_TABLE pt
        JOIN TEAMS t ON pt.team_id = t.team_id
        ORDER BY pt.points DESC, pt.won DESC, pt.nrr DESC
    """)

    rows = cursor.fetchall()
    columns = [col[0].upper() for col in cursor.description]
    leaderboard = [dict(zip(columns, row)) for row in rows]

    for team in leaderboard:
        tid = team['TEAM_ID']
        cursor.execute("""
            SELECT mr.winning_team_id, mr.method 
            FROM MATCH_RESULTS mr
            JOIN MATCHES m ON mr.match_id = m.match_id
            WHERE m.team1_id = :tid OR m.team2_id = :tid
            ORDER BY m.match_date DESC, m.match_id DESC
            FETCH FIRST 5 ROWS ONLY
        """, {'tid': tid})
        
        recent_form = []
        for mr_row in cursor.fetchall():
            winning_team_id = mr_row[0]
            method = mr_row[1]
            if method == 'No Result':
                recent_form.append('NR')
            elif winning_team_id == tid:
                recent_form.append('W')
            else:
                recent_form.append('L')
                
        team['FORM'] = recent_form

    cursor.close()
    conn.close()

    return render_template('index.html', leaderboard=leaderboard)

# =============================================
# ROUTE 2: MATCHES PAGE
# =============================================
@app.route('/matches')
def matches():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            m.match_id,
            t1.team_name AS team1,
            t2.team_name AS team2,
            v.venue_name,
            m.match_date,
            m.status,
            tw.team_name AS winner,
            mr.margin,
            mr.method,
            m.season
        FROM MATCHES m
        JOIN TEAMS t1 ON m.team1_id = t1.team_id
        JOIN TEAMS t2 ON m.team2_id = t2.team_id
        JOIN VENUES v ON m.venue_id = v.venue_id
        LEFT JOIN MATCH_RESULTS mr ON m.match_id = mr.match_id
        LEFT JOIN TEAMS tw ON mr.winning_team_id = tw.team_id
        ORDER BY m.match_id DESC
    """)

    rows = cursor.fetchall()
    columns = [col[0].upper() for col in cursor.description]
    matches_list = []
    for row in rows:
        d = dict(zip(columns, row))
        if d.get('MATCH_DATE'):
            try:
                d['MATCH_DATE'] = d['MATCH_DATE'].strftime('%d %b %Y')
            except Exception:
                d['MATCH_DATE'] = str(d['MATCH_DATE'])[:10]
        matches_list.append(d)

    cursor.execute("SELECT team_id, team_name FROM TEAMS ORDER BY team_name")
    teams_list = [{'team_id': r[0], 'team_name': r[1]} for r in cursor.fetchall()]

    cursor.execute("SELECT venue_id, venue_name, city FROM VENUES ORDER BY venue_name")
    venues_list = [{'venue_id': r[0], 'venue_name': r[1], 'city': r[2]} for r in cursor.fetchall()]

    cursor.close()
    conn.close()

    return render_template('matches.html',
                           matches=matches_list,
                           teams=teams_list,
                           venues=venues_list)

# =============================================
# ROUTE 3: TEAMS PAGE
# =============================================
@app.route('/teams')
def teams():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT t.team_id, t.team_name, t.city, t.coach, t.captain, t.home_ground
        FROM TEAMS t ORDER BY t.team_name
    """)
    rows = cursor.fetchall()
    columns = [col[0].upper() for col in cursor.description]
    teams_list = [dict(zip(columns, row)) for row in rows]

    cursor.execute("""
        SELECT p.player_name, p.team_id, p.role, p.nationality, p.age
        FROM PLAYERS p ORDER BY p.team_id, p.role
    """)
    rows = cursor.fetchall()
    columns = [col[0].upper() for col in cursor.description]
    players_list = [dict(zip(columns, row)) for row in rows]

    cursor.close()
    conn.close()

    return render_template('teams.html', teams=teams_list, players=players_list)

# =============================================
# ROUTE 4: ADD MATCH
# =============================================
@app.route('/add_match', methods=['POST'])
def add_match():
    team1_id   = request.form.get('team1_id', '').strip()
    team2_id   = request.form.get('team2_id', '').strip()
    venue_id   = request.form.get('venue_id', '').strip()
    match_date = request.form.get('match_date', '').strip()
    season     = request.form.get('season', 'IPL 2025').strip() or 'IPL 2025'

    if not team1_id or not team2_id or not venue_id or not match_date:
        flash('All fields are required.', 'error')
        return redirect(url_for('matches'))

    if team1_id == team2_id:
        flash('A team cannot play against itself.', 'error')
        return redirect(url_for('matches'))

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO MATCHES (match_id, team1_id, team2_id, venue_id, match_date, season, status)
            VALUES (
                (SELECT NVL(MAX(match_id), 0) + 1 FROM MATCHES),
                :t1, :t2, :v,
                TO_DATE(:d, 'YYYY-MM-DD'),
                :s,
                'Scheduled'
            )
        """, {'t1': int(team1_id), 't2': int(team2_id), 'v': int(venue_id), 'd': match_date, 's': season})
        conn.commit()
        flash('Match scheduled successfully!', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error scheduling match: {str(e)}', 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('matches'))

# =============================================
# ROUTE 5: MARK MATCH AS COMPLETED
# =============================================
@app.route('/mark_completed/<int:match_id>', methods=['POST'])
def mark_completed(match_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("UPDATE MATCHES SET status = 'Completed' WHERE match_id = :1", [match_id])
        conn.commit()
        flash(f'Match #{match_id} marked as Completed. You can now add the result.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error: {str(e)}', 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('matches'))

# =============================================
# ROUTE 6: DELETE MATCH
# =============================================
@app.route('/delete_match/<int:match_id>', methods=['POST'])
def delete_match(match_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT COUNT(*) FROM MATCH_RESULTS WHERE match_id = :1", [match_id])
        if cursor.fetchone()[0] > 0:
            flash(f'Match #{match_id} cannot be deleted because a result has already been recorded.', 'error')
        else:
            cursor.execute("DELETE FROM MATCHES WHERE match_id = :1", [match_id])
            conn.commit()
            flash(f'Match #{match_id} deleted successfully.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error deleting match: {str(e)}', 'error')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('matches'))

# =============================================
# ROUTE 7: ADD MATCH RESULT
# =============================================
@app.route('/add_result', methods=['GET', 'POST'])
def add_result():
    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        match_id     = request.form.get('match_id', '').strip()
        winning_team = request.form.get('winning_team_id', '').strip()
        margin       = request.form.get('margin', '').strip()
        method       = request.form.get('method', '').strip()

        if not match_id or not winning_team or not margin or not method:
            flash('All result fields are required.', 'error')
            cursor.close()
            conn.close()
            return redirect(url_for('add_result'))

        valid_methods = ('Runs', 'Wickets', 'Super Over', 'No Result')
        if method not in valid_methods:
            flash(f'Invalid method. Choose from: {", ".join(valid_methods)}', 'error')
            cursor.close()
            conn.close()
            return redirect(url_for('add_result'))

        try:
            mid  = int(match_id)
            wtid = int(winning_team)

            cursor.execute("""
                SELECT status, team1_id, team2_id, season FROM MATCHES WHERE match_id = :1
            """, [mid])
            row = cursor.fetchone()

            if row is None:
                flash(f'Match ID {mid} does not exist.', 'error')
                cursor.close(); conn.close()
                return redirect(url_for('add_result'))

            status, team1_id, team2_id, season = row

            if status != 'Completed':
                flash('Match must be marked as Completed before adding a result.', 'error')
                cursor.close(); conn.close()
                return redirect(url_for('add_result'))

            cursor.execute("SELECT COUNT(*) FROM MATCH_RESULTS WHERE match_id = :1", [mid])
            if cursor.fetchone()[0] > 0:
                flash('Result for this match is already recorded.', 'error')
                cursor.close(); conn.close()
                return redirect(url_for('add_result'))

            if method != 'No Result' and wtid not in (team1_id, team2_id):
                flash('The selected winning team is not playing in this match.', 'error')
                cursor.close(); conn.close()
                return redirect(url_for('add_result'))

            # ✅ FIX: Use composite PK (match_id, result_seq) — result_id does not exist
            cursor.execute("""
                INSERT INTO MATCH_RESULTS (match_id, result_seq, winning_team_id, margin, method, recorded_at)
                VALUES (
                    :mid,
                    1,
                    :wtid,
                    :margin,
                    :method,
                    SYSDATE
                )
            """, {
                'mid':    mid,
                'wtid':   wtid if method != 'No Result' else None,
                'margin': margin,
                'method': method
            })

            # ✅ FIX: NRR update includes season filter to match composite PK
            import re
            num_match = re.search(r'\d+', margin)
            num = int(num_match.group()) if num_match else 0
            loser_id = team2_id if wtid == team1_id else team1_id

            if method in ('Wickets', 'Super Over'):
                delta = round(num * 0.01, 3)
                cursor.execute(
                    "UPDATE POINTS_TABLE SET nrr = ROUND(nrr + :1, 3) WHERE team_id = :2 AND season = :3",
                    [delta, wtid, season]
                )
                cursor.execute(
                    "UPDATE POINTS_TABLE SET nrr = ROUND(nrr - :1, 3) WHERE team_id = :2 AND season = :3",
                    [delta, loser_id, season]
                )
            elif method == 'Runs':
                delta = round(num * 0.001, 3)
                cursor.execute(
                    "UPDATE POINTS_TABLE SET nrr = ROUND(nrr + :1, 3) WHERE team_id = :2 AND season = :3",
                    [delta, wtid, season]
                )
                cursor.execute(
                    "UPDATE POINTS_TABLE SET nrr = ROUND(nrr - :1, 3) WHERE team_id = :2 AND season = :3",
                    [delta, loser_id, season]
                )

            conn.commit()
            flash('Match result recorded successfully! Points table updated.', 'success')

        except Exception as e:
            conn.rollback()
            flash(f'Error recording result: {str(e)}', 'error')
        finally:
            cursor.close()
            conn.close()

        return redirect(url_for('matches'))

    # GET - load unrecorded completed matches
    cursor.execute("""
        SELECT m.match_id, t1.team_name, t2.team_name, m.match_date
        FROM MATCHES m
        JOIN TEAMS t1 ON m.team1_id = t1.team_id
        JOIN TEAMS t2 ON m.team2_id = t2.team_id
        WHERE m.match_id NOT IN (SELECT match_id FROM MATCH_RESULTS)
          AND m.status = 'Completed'
        ORDER BY m.match_id
    """)
    rows = cursor.fetchall()
    unrecorded_matches = [
        {
            'match_id': row[0],
            'label': f"Match {row[0]}: {row[1]} vs {row[2]} ({row[3].strftime('%d %b %Y')})"
        }
        for row in rows
    ]

    cursor.execute("SELECT team_id, team_name FROM TEAMS ORDER BY team_name")
    teams_list = [{'team_id': r[0], 'team_name': r[1]} for r in cursor.fetchall()]

    cursor.close()
    conn.close()

    return render_template('add_result.html', matches=unrecorded_matches, teams=teams_list)

# =============================================
# ROUTE 8: RANKING HISTORY
# =============================================
@app.route('/history')
def history():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT t.team_name, rh.old_rank, rh.new_rank, rh.points_at_time, rh.changed_at
        FROM RANKING_HISTORY rh
        JOIN TEAMS t ON rh.team_id = t.team_id
        ORDER BY rh.changed_at DESC
    """)

    rows = cursor.fetchall()
    columns = [col[0].upper() for col in cursor.description]
    history_list = [dict(zip(columns, row)) for row in rows]

    for h in history_list:
        if h['CHANGED_AT']:
            h['CHANGED_AT'] = h['CHANGED_AT'].strftime('%d %b %Y %H:%M')

    cursor.close()
    conn.close()

    return render_template('history.html', history=history_list)

# =============================================
# RUN APP
# =============================================
if __name__ == '__main__':
    app.run(debug=True)