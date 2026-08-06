"""
Advanced Student Management System
Flask + SQLite web application
Run: python app.py  ->  http://127.0.0.1:5000
"""

import os
import sqlite3
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, jsonify, send_from_directory, g
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "student_management.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

app = Flask(__name__)
app.config["SECRET_KEY"] = "royal-purple-sms-2025-secret"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_db():
    """Return a SQLite connection bound to the request."""
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create tables from schema.sql and seed a default admin."""
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        script = f.read()
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(script)
    # Seed default admin with a properly hashed password (idempotent)
    admin = conn.execute("SELECT id FROM admins WHERE username = ?", ("admin",)).fetchone()
    if admin is None:
        hashed = generate_password_hash("admin123")
        conn.execute(
            "INSERT INTO admins (username, password) VALUES (?, ?)",
            ("admin", hashed),
        )
    conn.commit()
    conn.close()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ---------------------------------------------------------------------------
# Auth decorator
# ---------------------------------------------------------------------------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ---------------------------------------------------------------------------
# Routes — Auth
# ---------------------------------------------------------------------------
@app.route("/")
def root():
    if "admin_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "admin_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        db = get_db()
        admin = db.execute(
            "SELECT * FROM admins WHERE username = ?", (username,)
        ).fetchone()
        if admin and check_password_hash(admin["password"], password):
            session["admin_id"] = admin["id"]
            session["username"] = admin["username"]
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    total_students = db.execute("SELECT COUNT(*) AS c FROM students").fetchone()["c"]
    total_courses = db.execute("SELECT COUNT(*) AS c FROM courses").fetchone()["c"]
    total_att = db.execute("SELECT COUNT(*) AS c FROM attendance").fetchone()["c"]
    present = db.execute(
        "SELECT COUNT(*) AS c FROM attendance WHERE status='Present'"
    ).fetchone()["c"]
    att_pct = round((present / total_att) * 100, 1) if total_att else 0.0

    avg_marks_row = db.execute("SELECT AVG(marks) AS a FROM marks").fetchone()
    avg_marks = round(avg_marks_row["a"], 1) if avg_marks_row["a"] else 0.0

    recent = db.execute(
        "SELECT full_name, student_id, admission_date FROM students ORDER BY id DESC LIMIT 5"
    ).fetchall()

    # Department distribution for charts
    dept_rows = db.execute(
        "SELECT department, COUNT(*) AS c FROM students GROUP BY department"
    ).fetchall()
    dept_labels = [r["department"] or "Unassigned" for r in dept_rows]
    dept_counts = [r["c"] for r in dept_rows]

    # Gender distribution
    gender_rows = db.execute(
        "SELECT gender, COUNT(*) AS c FROM students GROUP BY gender"
    ).fetchall()
    gender_labels = [r["gender"] or "N/A" for r in gender_rows]
    gender_counts = [r["c"] for r in gender_rows]

    # Attendance trend (last 7 recorded dates)
    trend_rows = db.execute(
        """
        SELECT date,
               SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END) AS p,
               COUNT(*) AS t
        FROM attendance
        GROUP BY date
        ORDER BY date DESC
        LIMIT 7
        """
    ).fetchall()
    trend_rows = list(reversed(trend_rows))
    trend_labels = [r["date"] for r in trend_rows]
    trend_pcts = [round((r["p"] / r["t"]) * 100, 1) if r["t"] else 0 for r in trend_rows]

    return render_template(
        "dashboard.html",
        total_students=total_students,
        total_courses=total_courses,
        att_pct=att_pct,
        avg_marks=avg_marks,
        recent=recent,
        dept_labels=dept_labels,
        dept_counts=dept_counts,
        gender_labels=gender_labels,
        gender_counts=gender_counts,
        trend_labels=trend_labels,
        trend_pcts=trend_pcts,
    )


# ---------------------------------------------------------------------------
# Students
# ---------------------------------------------------------------------------
@app.route("/students")
@login_required
def students():
    db = get_db()
    search = request.args.get("search", "").strip()
    course_filter = request.args.get("course", "").strip()
    gender_filter = request.args.get("gender", "").strip()

    query = "SELECT * FROM students WHERE 1=1"
    params = []
    if search:
        query += " AND (full_name LIKE ? OR student_id LIKE ? OR email LIKE ?)"
        like = f"%{search}%"
        params += [like, like, like]
    if course_filter:
        query += " AND course = ?"
        params.append(course_filter)
    if gender_filter:
        query += " AND gender = ?"
        params.append(gender_filter)
    query += " ORDER BY id DESC"
    rows = db.execute(query, params).fetchall()
    courses = db.execute("SELECT course_name FROM courses ORDER BY course_name").fetchall()
    return render_template(
        "students.html",
        students=rows,
        courses=[c["course_name"] for c in courses],
        search=search,
        course_filter=course_filter,
        gender_filter=gender_filter,
    )


@app.route("/students/add", methods=["GET", "POST"])
@login_required
def add_student():
    db = get_db()
    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip()
        full_name = request.form.get("full_name", "").strip()
        gender = request.form.get("gender", "").strip()
        dob = request.form.get("dob", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        course = request.form.get("course", "").strip()
        department = request.form.get("department", "").strip()
        year = request.form.get("year", "").strip()
        admission_date = request.form.get("admission_date", "").strip()

        if not student_id or not full_name:
            flash("Student ID and Full Name are required.", "error")
            return redirect(url_for("add_student"))

        # Photo upload
        photo_name = ""
        file = request.files.get("photo")
        if file and file.filename and allowed_file(file.filename):
            fname = secure_filename(file.filename)
            photo_name = f"{student_id}_{fname}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], photo_name))

        try:
            db.execute(
                """INSERT INTO students
                   (student_id, full_name, gender, dob, email, phone, address,
                    course, department, year, admission_date, photo)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (student_id, full_name, gender, dob, email, phone, address,
                 course, department, year, admission_date, photo_name),
            )
            db.commit()
            flash("Student added successfully.", "success")
            return redirect(url_for("students"))
        except sqlite3.IntegrityError:
            flash("Student ID already exists.", "error")
            return redirect(url_for("add_student"))

    courses = db.execute("SELECT course_name FROM courses ORDER BY course_name").fetchall()
    return render_template("add_student.html", courses=[c["course_name"] for c in courses])


@app.route("/students/edit/<int:sid>", methods=["GET", "POST"])
@login_required
def edit_student(sid):
    db = get_db()
    student = db.execute("SELECT * FROM students WHERE id = ?", (sid,)).fetchone()
    if not student:
        flash("Student not found.", "error")
        return redirect(url_for("students"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        gender = request.form.get("gender", "").strip()
        dob = request.form.get("dob", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        course = request.form.get("course", "").strip()
        department = request.form.get("department", "").strip()
        year = request.form.get("year", "").strip()
        admission_date = request.form.get("admission_date", "").strip()

        photo_name = student["photo"]
        file = request.files.get("photo")
        if file and file.filename and allowed_file(file.filename):
            fname = secure_filename(file.filename)
            photo_name = f"{student['student_id']}_{fname}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], photo_name))

        db.execute(
            """UPDATE students SET full_name=?, gender=?, dob=?, email=?, phone=?,
               address=?, course=?, department=?, year=?, admission_date=?, photo=?
               WHERE id=?""",
            (full_name, gender, dob, email, phone, address, course, department,
             year, admission_date, photo_name, sid),
        )
        db.commit()
        flash("Student updated successfully.", "success")
        return redirect(url_for("students"))

    courses = db.execute("SELECT course_name FROM courses ORDER BY course_name").fetchall()
    return render_template(
        "edit_student.html",
        student=student,
        courses=[c["course_name"] for c in courses],
    )


@app.route("/students/delete/<int:sid>", methods=["POST"])
@login_required
def delete_student(sid):
    db = get_db()
    student = db.execute("SELECT * FROM students WHERE id = ?", (sid,)).fetchone()
    if student:
        db.execute("DELETE FROM students WHERE id = ?", (sid,))
        db.execute("DELETE FROM attendance WHERE student_id = ?", (student["student_id"],))
        db.execute("DELETE FROM marks WHERE student_id = ?", (student["student_id"],))
        db.commit()
        flash("Student deleted.", "info")
    return redirect(url_for("students"))


@app.route("/students/view/<int:sid>")
@login_required
def view_student(sid):
    db = get_db()
    student = db.execute("SELECT * FROM students WHERE id = ?", (sid,)).fetchone()
    if not student:
        flash("Student not found.", "error")
        return redirect(url_for("students"))

    att = db.execute(
        "SELECT * FROM attendance WHERE student_id = ? ORDER BY date DESC",
        (student["student_id"],),
    ).fetchall()
    marks = db.execute(
        "SELECT * FROM marks WHERE student_id = ? ORDER BY id DESC",
        (student["student_id"],),
    ).fetchall()

    total_att = len(att)
    present = sum(1 for a in att if a["status"] == "Present")
    att_pct = round((present / total_att) * 100, 1) if total_att else 0.0

    total_marks = sum(m["marks"] for m in marks)
    gpa = round(total_marks / len(marks) / 25, 2) if marks else 0.0

    return render_template(
        "view_student.html",
        student=student,
        attendance=att,
        marks=marks,
        att_pct=att_pct,
        gpa=gpa,
        total_att=total_att,
        present=present,
    )


# ---------------------------------------------------------------------------
# Attendance
# ---------------------------------------------------------------------------
@app.route("/attendance", methods=["GET", "POST"])
@login_required
def attendance():
    db = get_db()
    if request.method == "POST":
        date = request.form.get("date")
        student_ids = request.form.getlist("student_ids")
        statuses = request.form.getlist("statuses")
        for sid, status in zip(student_ids, statuses):
            existing = db.execute(
                "SELECT id FROM attendance WHERE student_id=? AND date=?",
                (sid, date),
            ).fetchone()
            if existing:
                db.execute(
                    "UPDATE attendance SET status=? WHERE id=?",
                    (status, existing["id"]),
                )
            else:
                db.execute(
                    "INSERT INTO attendance (student_id, date, status) VALUES (?,?,?)",
                    (sid, date, status),
                )
        db.commit()
        flash("Attendance saved.", "success")
        return redirect(url_for("attendance"))

    date = request.args.get("date")
    students = db.execute("SELECT student_id, full_name FROM students ORDER BY full_name").fetchall()
    records = {}
    if date:
        rows = db.execute(
            "SELECT student_id, status FROM attendance WHERE date=?", (date,)
        ).fetchall()
        records = {r["student_id"]: r["status"] for r in rows}

    # Monthly report
    month = request.args.get("month")
    monthly = []
    if month:
        monthly = db.execute(
            """SELECT s.student_id, s.full_name,
                      SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) AS present,
                      COUNT(a.id) AS total
               FROM students s
               LEFT JOIN attendance a
                 ON s.student_id = a.student_id AND strftime('%Y-%m', a.date) = ?
               GROUP BY s.student_id
               ORDER BY s.full_name""",
            (month,),
        ).fetchall()

    return render_template(
        "attendance.html",
        students=students,
        records=records,
        date=date,
        month=month,
        monthly=monthly,
    )


# ---------------------------------------------------------------------------
# Marks
# ---------------------------------------------------------------------------
@app.route("/marks", methods=["GET", "POST"])
@login_required
def marks():
    db = get_db()
    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip()
        subject = request.form.get("subject", "").strip()
        marks_val = request.form.get("marks", "").strip()
        if not student_id or not subject or not marks_val:
            flash("All fields are required.", "error")
            return redirect(url_for("marks"))
        try:
            marks_val = float(marks_val)
        except ValueError:
            flash("Marks must be a number.", "error")
            return redirect(url_for("marks"))

        grade = calc_grade(marks_val)
        db.execute(
            "INSERT INTO marks (student_id, subject, marks, grade) VALUES (?,?,?,?)",
            (student_id, subject, marks_val, grade),
        )
        db.commit()
        flash("Marks added.", "success")
        return redirect(url_for("marks"))

    rows = db.execute(
        """SELECT m.id, m.student_id, s.full_name, m.subject, m.marks, m.grade
           FROM marks m
           JOIN students s ON s.student_id = m.student_id
           ORDER BY m.id DESC"""
    ).fetchall()
    students = db.execute("SELECT student_id, full_name FROM students ORDER BY full_name").fetchall()
    return render_template("marks.html", marks=rows, students=students)


@app.route("/marks/update/<int:mid>", methods=["POST"])
@login_required
def update_marks(mid):
    db = get_db()
    marks_val = request.form.get("marks", "").strip()
    try:
        marks_val = float(marks_val)
    except ValueError:
        flash("Marks must be a number.", "error")
        return redirect(url_for("marks"))
    grade = calc_grade(marks_val)
    db.execute("UPDATE marks SET marks=?, grade=? WHERE id=?", (marks_val, grade, mid))
    db.commit()
    flash("Marks updated.", "success")
    return redirect(url_for("marks"))


@app.route("/marks/delete/<int:mid>", methods=["POST"])
@login_required
def delete_marks(mid):
    db = get_db()
    db.execute("DELETE FROM marks WHERE id=?", (mid,))
    db.commit()
    flash("Marks record deleted.", "info")
    return redirect(url_for("marks"))


def calc_grade(m):
    if m >= 90:
        return "A+"
    if m >= 80:
        return "A"
    if m >= 70:
        return "B"
    if m >= 60:
        return "C"
    if m >= 50:
        return "D"
    return "F"


@app.template_filter("grade_from_marks")
def grade_from_marks(m):
    return calc_grade(m)


# ---------------------------------------------------------------------------
# Courses
# ---------------------------------------------------------------------------
@app.route("/courses", methods=["GET", "POST"])
@login_required
def courses():
    db = get_db()
    if request.method == "POST":
        course_name = request.form.get("course_name", "").strip()
        department = request.form.get("department", "").strip()
        duration = request.form.get("duration", "").strip()
        if course_name:
            db.execute(
                "INSERT INTO courses (course_name, department, duration) VALUES (?,?,?)",
                (course_name, department, duration),
            )
            db.commit()
            flash("Course added.", "success")
        return redirect(url_for("courses"))

    all_courses = db.execute("SELECT * FROM courses ORDER BY id DESC").fetchall()
    course_list = []
    for c in all_courses:
        count = db.execute(
            "SELECT COUNT(*) AS c FROM students WHERE course=?", (c["course_name"],)
        ).fetchone()["c"]
        course_list.append({**dict(c), "student_count": count})
    return render_template("courses.html", courses=course_list)


@app.route("/courses/edit/<int:cid>", methods=["POST"])
@login_required
def edit_course(cid):
    db = get_db()
    course_name = request.form.get("course_name", "").strip()
    department = request.form.get("department", "").strip()
    duration = request.form.get("duration", "").strip()
    db.execute(
        "UPDATE courses SET course_name=?, department=?, duration=? WHERE id=?",
        (course_name, department, duration, cid),
    )
    db.commit()
    flash("Course updated.", "success")
    return redirect(url_for("courses"))


@app.route("/courses/delete/<int:cid>", methods=["POST"])
@login_required
def delete_course(cid):
    db = get_db()
    db.execute("DELETE FROM courses WHERE id=?", (cid,))
    db.commit()
    flash("Course deleted.", "info")
    return redirect(url_for("courses"))


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
@app.route("/reports")
@login_required
def reports():
    db = get_db()
    rows = db.execute(
        """SELECT s.*,
                  (SELECT COUNT(*) FROM attendance a WHERE a.student_id=s.student_id AND a.status='Present') AS present,
                  (SELECT COUNT(*) FROM attendance a WHERE a.student_id=s.student_id) AS total_att,
                  (SELECT AVG(marks) FROM marks m WHERE m.student_id=s.student_id) AS avg_marks
           FROM students s
           ORDER BY s.full_name"""
    ).fetchall()
    students = []
    for r in rows:
        d = dict(r)
        avg = round(d["avg_marks"], 1) if d["avg_marks"] else 0.0
        d["avg_marks"] = avg
        d["grade"] = calc_grade(avg)
        students.append(d)
    return render_template("reports.html", students=students)


# ---------------------------------------------------------------------------
# Feedback
# ---------------------------------------------------------------------------
@app.route("/feedback", methods=["GET", "POST"])
@login_required
def feedback():
    db = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()
        if name and email and message:
            db.execute(
                "INSERT INTO feedback (name, email, message) VALUES (?,?,?)",
                (name, email, message),
            )
            db.commit()
            flash("Feedback submitted.", "success")
        else:
            flash("All fields are required.", "error")
        return redirect(url_for("feedback"))

    messages = db.execute("SELECT * FROM feedback ORDER BY id DESC").fetchall()
    return render_template("feedback.html", feedback=messages)


@app.route("/feedback/delete/<int:fid>", methods=["POST"])
@login_required
def delete_feedback(fid):
    db = get_db()
    db.execute("DELETE FROM feedback WHERE id=?", (fid,))
    db.commit()
    flash("Feedback deleted.", "info")
    return redirect(url_for("feedback"))


# ---------------------------------------------------------------------------
# API endpoints for charts / dashboard
# ---------------------------------------------------------------------------
@app.route("/api/stats")
@login_required
def api_stats():
    db = get_db()
    return jsonify({
        "students": db.execute("SELECT COUNT(*) AS c FROM students").fetchone()["c"],
        "courses": db.execute("SELECT COUNT(*) AS c FROM courses").fetchone()["c"],
        "attendance": db.execute("SELECT COUNT(*) AS c FROM attendance").fetchone()["c"],
        "marks": db.execute("SELECT COUNT(*) AS c FROM marks").fetchone()["c"],
    })


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="127.0.0.1", port=5000)
