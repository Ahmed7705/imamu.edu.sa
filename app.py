from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
from pathlib import Path
import random

app = Flask(__name__)
app.secret_key = "secret123"
DB_PATH = Path(__file__).parent / "data" / "awareness_training.db"


# -----------------------------
# Database Connection
# -----------------------------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# -----------------------------
# Login Requirement Filter
# -----------------------------
def require_login(f):
    def decorated_function(*args, **kwargs):
        allowed_routes = {'warning', 'index', 'login', 'admin_login', 'static'}
        if 'user_id' not in session and 'is_admin' not in session and request.endpoint not in allowed_routes:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function



# -----------------------------
# Pages
# -----------------------------
@app.route('/')
def warning():
    return render_template('security_notice.html')


@app.route('/home')
def index():
    return render_template('index.html')


# -----------------------------
# Unified Login
# -----------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get("email")
        password = request.form.get("password")
        user_type = request.form.get("user_type", "student")  # Default to student

        # Admin login
        if user_type == "admin":
            if email == "admin@imu.edu.sa" and password == "123":
                # Check if trying to login as student with admin credentials
                if request.form.get('user_type') == 'student':
                    flash("❌ Admin cannot login as student. Please use the admin login.", 'error')
                    return redirect(url_for('login'))
                session["is_admin"] = True
                return redirect(url_for('admin_dashboard'))
            else:
                flash("❌ Invalid admin credentials.", 'error')
                return render_template('login.html')
        
        # Student login
        else:
            # Prevent admin from logging in as student
            if email == "admin@imu.edu.sa" and password == "123":
                flash("❌ Please use the admin login to access the admin dashboard.", 'error')
                return render_template('login.html')
                
            # Allowed domains for students
            if not (email.endswith("@gmail.com") or email.endswith("@imu.edu.sa")):
                flash("❌ Only Gmail or Imam University emails are allowed for students.", 'error')
                return render_template('login.html')

            conn = get_db()
            cur = conn.cursor()

            cur.execute("SELECT user_id, password, name FROM Users WHERE email = ?", (email,))
            user = cur.fetchone()

            # Existing user
            if user:
                if password == user["password"]:
                    session["user_id"] = user["user_id"]
                    session["name"] = user["name"]

                    sim = conn.execute("SELECT sim_id FROM Simulations ORDER BY RANDOM() LIMIT 1").fetchone()
                    conn.close()

                    if sim:
                        return redirect(url_for('simulate', sim_id=sim['sim_id']))
                    else:
                        return redirect(url_for('student_dashboard'))
                else:
                    flash("❌ Incorrect password.", 'error')
                    conn.close()
                    return render_template('login.html')

            # New user (auto-register)
            else:
                try:
                    cur.execute("""
                        INSERT INTO Users (name, email, password) 
                        VALUES (?, ?, ?)
                    """, (email.split('@')[0].capitalize(), email, password))

                    conn.commit()
                    new_id = cur.lastrowid
                    session["user_id"] = new_id
                    session["name"] = email.split('@')[0].capitalize()

                    sim = conn.execute("SELECT sim_id FROM Simulations ORDER BY RANDOM() LIMIT 1").fetchone()
                    conn.close()

                    if sim:
                        return redirect(url_for('simulate', sim_id=sim['sim_id']))
                    else:
                        return redirect(url_for('student_dashboard'))
                except Exception as e:
                    conn.rollback()
                    flash("❌ An error occurred. Please try again.", 'error')
                    return render_template('login.html')

    # GET request - show login form
    return render_template('login.html')


# -----------------------------
# Simulation Page (Students Only)
# -----------------------------
@app.route('/simulate/<int:sim_id>')
def simulate(sim_id):
    # Check if user is logged in and is a student (not admin)
    if not session.get('user_id') or session.get('is_admin'):
        flash("Access denied. Please log in as a student.", 'error')
        return redirect(url_for('login'))
        
    conn = get_db()
    sim = conn.execute("SELECT * FROM Simulations WHERE sim_id=?", (sim_id,)).fetchone()
    
    if not sim:
        conn.close()
        flash("Simulation not found.", 'error')
        return redirect(url_for('student_dashboard'))
        
    emails = conn.execute("SELECT * FROM Emails WHERE sim_id=?", (sim_id,)).fetchall()
    conn.close()

    emails = list(emails)
    random.shuffle(emails)
    
    # Add current year for the footer
    from datetime import datetime
    current_year = datetime.now().year

    return render_template('simulation.html', sim=sim, emails=emails, current_year=current_year)


# -----------------------------
# Submit Simulation Results
# -----------------------------
@app.route('/submit_sim', methods=['POST'])
def submit_sim():
    conn = None
    try:
        # Get form data
        sim_id = int(request.form.get('sim_id'))
        user_id = session.get('user_id')
        
        # Validate user is logged in
        if not user_id:
            flash('Please log in first', 'error')
            return redirect(url_for('login'))
            
        print(f"[DEBUG] Processing submission for user {user_id}, simulation {sim_id}")

        # Database connection
        conn = get_db()
        cur = conn.cursor()

        # Get all emails for this simulation
        cur.execute("SELECT email_id, correct_label FROM Emails WHERE sim_id=?", (sim_id,))
        emails = cur.fetchall()
        total = len(emails)
        print(f"[DEBUG] Found {total} emails for simulation {sim_id}")

        if total == 0:
            flash('Error: No emails found for this simulation', 'error')
            return redirect(url_for('student_dashboard'))

        # Create a new result entry
        cur.execute("""
            INSERT INTO SimulationResults (user_id, sim_id, score, total)
            VALUES (?, ?, ?, ?)
        """, (user_id, sim_id, 0, total))
        result_id = cur.lastrowid

        # Process each email response
        correct = 0
        for e in emails:
            eid = e['email_id']
            correct_label = e['correct_label']
            selected = request.form.get(f"email_{eid}")

            # Determine if the answer is correct
            if selected is not None:
                selected_val = int(selected)
                is_correct = int(selected_val == correct_label)
            else:
                selected_val = None
                is_correct = 0

            if is_correct:
                correct += 1

            # Save the answer
            cur.execute("""
                INSERT INTO Answers (result_id, email_id, selected_label, is_correct)
                VALUES (?, ?, ?, ?)
            """, (result_id, eid, selected_val, is_correct))

        # Calculate and save final score
        score = int((correct / total) * 100) if total > 0 else 0
        cur.execute("UPDATE SimulationResults SET score=? WHERE result_id=?", (score, result_id))
        
        # Commit all changes
        conn.commit()
        
        flash(f"Simulation completed successfully! Score: {score}% ({correct}/{total})", 'success')
        return redirect(url_for('student_dashboard'))
        
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"[ERROR] Error in submit_sim: {str(e)}")
        flash('An error occurred while saving the results. Please try again.', 'error')
        return redirect(url_for('student_dashboard'))
        
    finally:
        if conn:
            conn.close()


# -----------------------------
# Student Dashboard
# -----------------------------
@app.route('/student_dashboard')
def student_dashboard():
    if 'user_id' not in session:
        flash('Please log in first', 'error')
        return redirect(url_for('login'))
        
    user_id = session['user_id']
    conn = None
    try:
        conn = get_db()
        
        # Get user's name for the dashboard
        user = conn.execute("SELECT name FROM Users WHERE user_id = ?", (user_id,)).fetchone()
        
        # Get all results for the user
        results = conn.execute("""
            SELECT r.result_id, r.score, r.total, r.timestamp, s.title
            FROM SimulationResults r
            JOIN Simulations s ON r.sim_id = s.sim_id
            WHERE r.user_id = ?
            ORDER BY r.timestamp DESC
        """, (user_id,)).fetchall()
        
        # Debug: Print the number of results found
        print(f"[DEBUG] Found {len(results)} results for user {user_id}")
        
        return render_template('student_dashboard.html', 
                             results=results, 
                             user_name=user['name'] if user else 'User')
        
    except Exception as e:
        print(f"[ERROR] Error in student_dashboard: {str(e)}")
        flash('An error occurred while loading the results.', 'error')
        return render_template('student_dashboard.html', results=[])
        
    finally:
        if conn:
            conn.close()


# -----------------------------
# Logout
# -----------------------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# -----------------------------
# Admin Login (Legacy - Redirects to new unified login)
# -----------------------------
@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form.get("email")
        password = request.form.get("password")
        
        if email == "admin@imu.edu.sa" and password == "123":
            session["is_admin"] = True
            return redirect(url_for('admin_dashboard'))
        else:
            flash("❌ Invalid admin credentials.", 'error')
            return redirect(url_for('login') + '?type=admin')
    
    return redirect(url_for('login') + '?type=admin')


# ---------------------------
# Export Results to CSV
# ---------------------------
@app.route('/export_results')
def export_results():
    if not session.get("is_admin"):
        return redirect(url_for('admin_login'))
    
    conn = get_db()
    rows = conn.execute("""
        SELECT 
            u.name as student_name,
            u.email as student_email,
            s.title as simulation_title,
            r.score,
            r.total,
            r.timestamp
        FROM SimulationResults r
        LEFT JOIN Users u ON r.user_id = u.user_id
        LEFT JOIN Simulations s ON r.sim_id = s.sim_id
        ORDER BY r.timestamp DESC
    """).fetchall()
    conn.close()
    
    # Create CSV content
    import csv
    from io import StringIO
    from flask import Response
    
    output = StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(['Student Name', 'Email', 'Simulation', 'Score %', 'Correct/Total', 'Date'])
    
    # Write data rows
    for row in rows:
        writer.writerow([
            row['student_name'],
            row['student_email'],
            row['simulation_title'],
            f"{row['score']:.1f}%",
            f"{int(round(row['score'] * row['total'] / 100))}/{row['total']}",
            row['timestamp']
        ])
    
    # Create response with CSV data
    output.seek(0)
    response = Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=simulation_results.csv"}
    )
    
    return response

# ---------------------------
# Admin Dashboard with Pagination
# ---------------------------
@app.route('/admin_dashboard')
def admin_dashboard():
    if not session.get("is_admin"):
        return redirect(url_for('admin_login'))

    # Get page number from query parameters, default to 1
    page = request.args.get('page', 1, type=int)
    per_page = 10  # Number of items per page
    offset = (page - 1) * per_page

    conn = get_db()
    
    # Get total count of results for pagination
    total_results = conn.execute("""
        SELECT COUNT(*) as count
        FROM SimulationResults
    """).fetchone()['count']
    
    # Calculate total pages
    total_pages = (total_results + per_page - 1) // per_page
    
    # Get paginated results
    rows = conn.execute("""
        SELECT r.result_id, u.name, u.email, s.title, r.score, r.total, r.timestamp
        FROM SimulationResults r
        LEFT JOIN Users u ON r.user_id = u.user_id
        LEFT JOIN Simulations s ON r.sim_id = s.sim_id
        ORDER BY r.timestamp DESC
        LIMIT ? OFFSET ?
    """, (per_page, offset)).fetchall()
    
    # Get dashboard statistics
    stats = conn.execute("""
        SELECT 
            (SELECT COUNT(DISTINCT user_id) FROM Users) as total_students,
            (SELECT COUNT(*) FROM SimulationResults) as total_simulations,
            (SELECT ROUND(AVG(score), 1) FROM SimulationResults) as avg_score,
            (SELECT COUNT(*) FROM SimulationResults WHERE DATE(timestamp) = DATE('now')) as attempts_today
    """).fetchone()
    
    conn.close()

    return render_template('admin_dashboard.html', 
                         rows=rows, 
                         page=page, 
                         total_pages=total_pages,
                         stats=stats)

# ---------------------------
# تفاصيل نتيجة طالب
# ---------------------------
@app.route('/result/<int:result_id>')
def result_detail(result_id):
    if not session.get("is_admin"):
        return redirect(url_for('admin_login'))

    conn = get_db()
    result = conn.execute("""
        SELECT r.*, u.name, u.email, s.title
        FROM SimulationResults r
        LEFT JOIN Users u ON r.user_id = u.user_id
        LEFT JOIN Simulations s ON r.sim_id = s.sim_id
        WHERE r.result_id = ?
    """, (result_id,)).fetchone()

    answers = conn.execute("""
        SELECT a.*, e.subject, e.body, e.correct_label
        FROM Answers a
        JOIN Emails e ON a.email_id = e.email_id
        WHERE a.result_id = ?
    """, (result_id,)).fetchall()
    conn.close()

    if not result:
        return redirect(url_for('admin_dashboard'))

    return render_template('result_detail.html', r=result, answers=answers)

# ---------------------------
# تسجيل خروج الادمن
# ---------------------------
@app.route('/admin_logout')
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for('admin_login'))

# ---------------------------
# View Student Results
# ---------------------------
@app.route('/student/results/<int:result_id>')
@require_login
def student_results(result_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db()
    
    # Get the result and verify it belongs to the current student
    result = conn.execute("""
        SELECT sr.*, s.title as sim_title, u.name as student_name
        FROM SimulationResults sr
        JOIN Simulations s ON sr.sim_id = s.sim_id
        JOIN Users u ON sr.user_id = u.user_id
        WHERE sr.result_id = ? AND sr.user_id = ?
    """, (result_id, session['user_id'])).fetchone()
    
    if not result:
        flash('Result not found or access denied', 'error')
        return redirect(url_for('student_dashboard'))
    
    # Get all answers for this result
    answers = conn.execute("""
        SELECT a.*, e.sender, e.subject, e.body, e.correct_label
        FROM Answers a
        JOIN Emails e ON a.email_id = e.email_id
        WHERE a.result_id = ?
        ORDER BY a.answer_id
    """, (result_id,)).fetchall()
    
    # Format the timestamp
    from datetime import datetime
    timestamp = datetime.strptime(result['timestamp'], '%Y-%m-%d %H:%M:%S')
    formatted_date = timestamp.strftime('%B %d, %Y at %I:%M %p')
    
    # Get the actual count of correct answers for this specific test
    correct_answers = conn.execute("""
        SELECT COUNT(*) as correct_count 
        FROM Answers a 
        JOIN Emails e ON a.email_id = e.email_id 
        WHERE a.result_id = ? AND a.is_correct = 1
    """, (result_id,)).fetchone()['correct_count']
    
    # Get total number of questions in this test
    total_questions = conn.execute("""
        SELECT COUNT(*) as total 
        FROM Answers 
        WHERE result_id = ?
    """, (result_id,)).fetchone()['total']
    
    # Calculate the score and incorrect answers
    score_num = int(correct_answers)
    total_num = int(total_questions)
    incorrect_num = total_num - score_num
    
    # Calculate percentage (for the template's conditional logic)
    percentage = round((score_num / total_num * 100) if total_num > 0 else 0)
    
    # For debugging
    print(f"Debug - Result ID: {result_id}, Correct: {score_num}, Total: {total_num}, Incorrect: {incorrect_num}, Percentage: {percentage}")
    
    conn.close()
    
    return render_template('student_results.html', 
                         result=dict(result), 
                         answers=answers,
                         percentage=percentage,
                         score_num=score_num,
                         total_num=total_num,
                         formatted_date=formatted_date)

# -----------------------------
# Run App
# -----------------------------
if __name__ == '__main__':
    app.run(debug=True)




