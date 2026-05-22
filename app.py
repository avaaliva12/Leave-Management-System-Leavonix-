# app.py

from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = "hr_secret_key_2024"

DATABASE = "hr_dashboard.db"

# =========================
# ADMIN CREDENTIALS (demo)
# =========================
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"
EMPLOYEE_PIN = "1234"  # Shared demo PIN for all employees

# =========================
# DATABASE CONNECTION
# =========================

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# =========================
# INITIALIZE DATABASE
# =========================

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            department TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS leave_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            leave_type TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            reason TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            applied_on TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (employee_id) REFERENCES employees(id)
        )
    """)
    conn.commit()
    conn.close()


# =========================
# LOGIN REQUIRED DECORATORS
# =========================

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash("Please log in as admin to access this page.", "danger")
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated


def employee_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('employee_id'):
            flash("Please log in as an employee to access this page.", "danger")
            return redirect(url_for('employee_login'))
        return f(*args, **kwargs)
    return decorated


# =========================
# HOME PAGE
# =========================

@app.route("/")
def home():
    return render_template("index.html")


# =========================
# ADMIN LOGIN
# =========================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            session['admin_name'] = username
            flash("Welcome back, Admin!", "success")
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid username or password.", "danger")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop('admin_logged_in', None)
    session.pop('admin_name', None)
    flash("You have been logged out.", "success")
    return redirect(url_for('admin_login'))


# =========================
# EMPLOYEE LOGIN
# =========================

@app.route("/employee/login", methods=["GET", "POST"])
def employee_login():
    if session.get('employee_id'):
        return redirect(url_for('employee_dashboard'))
    conn = get_db()
    employees = conn.execute("SELECT * FROM employees ORDER BY name ASC").fetchall()
    conn.close()
    if request.method == "POST":
        employee_id = request.form.get("employee_id", "").strip()
        pin = request.form.get("pin", "").strip()
        if pin == EMPLOYEE_PIN and employee_id:
            conn = get_db()
            emp = conn.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
            conn.close()
            if emp:
                session['employee_id'] = emp['id']
                session['employee_name'] = emp['name']
                flash(f"Welcome, {emp['name']}!", "success")
                return redirect(url_for('employee_dashboard'))
            else:
                flash("Employee not found.", "danger")
        else:
            flash("Invalid PIN. Please try again.", "danger")
    return render_template("employee_login.html", employees=employees)


@app.route("/employee/logout")
def employee_logout():
    session.pop('employee_id', None)
    session.pop('employee_name', None)
    flash("You have been logged out.", "success")
    return redirect(url_for('employee_login'))


# =========================
# ADMIN DASHBOARD
# =========================

@app.route("/admin")
@admin_required
def admin_dashboard():
    conn = get_db()
    employees = conn.execute("SELECT * FROM employees ORDER BY id DESC").fetchall()
    leave_requests = conn.execute("""
        SELECT lr.*, e.name AS employee_name, e.department
        FROM leave_requests lr
        JOIN employees e ON lr.employee_id = e.id
        ORDER BY lr.id DESC
    """).fetchall()
    total = conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
    pending = conn.execute("SELECT COUNT(*) FROM leave_requests WHERE status = 'Pending'").fetchone()[0]
    approved = conn.execute("SELECT COUNT(*) FROM leave_requests WHERE status = 'Approved'").fetchone()[0]
    rejected = conn.execute("SELECT COUNT(*) FROM leave_requests WHERE status = 'Rejected'").fetchone()[0]
    department_counts = conn.execute("""
        SELECT department, COUNT(*) as total FROM employees GROUP BY department
    """).fetchall()
    dept_data = {row["department"]: row["total"] for row in department_counts}
    hr_count = dept_data.get("Human Resources", 0)
    finance_count = dept_data.get("Finance", 0)
    it_count = dept_data.get("Information Technology (IT)", 0)
    marketing_count = dept_data.get("Marketing", 0)
    conn.close()
    return render_template(
        "admin_dashboard.html",
        employees=employees, leave_requests=leave_requests,
        total=total, pending=pending, approved=approved, rejected=rejected,
        hr_count=hr_count, finance_count=finance_count,
        it_count=it_count, marketing_count=marketing_count
    )


# =========================
# ADD EMPLOYEE
# =========================

@app.route("/add_employee", methods=["POST"])
@admin_required
def add_employee():
    name = request.form.get("name", "").strip()
    department = request.form.get("department", "").strip()
    if not name or not department:
        flash("Name and department are required.", "danger")
        return redirect(url_for("admin_dashboard"))
    conn = get_db()
    conn.execute("INSERT INTO employees (name, department) VALUES (?, ?)", (name, department))
    conn.commit()
    conn.close()
    flash(f"Employee '{name}' added successfully.", "success")
    return redirect(url_for("admin_dashboard"))


# =========================
# DELETE EMPLOYEE
# =========================

@app.route("/delete_employee/<int:employee_id>")
@admin_required
def delete_employee(employee_id):
    conn = get_db()
    employee = conn.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
    if not employee:
        conn.close()
        flash("Employee not found.", "danger")
        return redirect(url_for("admin_dashboard"))
    conn.execute("DELETE FROM leave_requests WHERE employee_id = ?", (employee_id,))
    conn.execute("DELETE FROM employees WHERE id = ?", (employee_id,))
    conn.commit()
    conn.close()
    flash(f"Employee '{employee['name']}' deleted successfully.", "warning")
    return redirect(url_for("admin_dashboard"))


# =========================
# APPROVE / REJECT LEAVE
# =========================

@app.route("/leave/approve/<int:leave_id>")
@admin_required
def approve_leave(leave_id):
    conn = get_db()
    conn.execute("UPDATE leave_requests SET status = 'Approved' WHERE id = ?", (leave_id,))
    conn.commit()
    conn.close()
    flash("Leave request approved successfully.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/leave/reject/<int:leave_id>")
@admin_required
def reject_leave(leave_id):
    conn = get_db()
    conn.execute("UPDATE leave_requests SET status = 'Rejected' WHERE id = ?", (leave_id,))
    conn.commit()
    conn.close()
    flash("Leave request rejected.", "warning")
    return redirect(url_for("admin_dashboard"))


# =========================
# EMPLOYEE DASHBOARD
# =========================

@app.route("/employee")
@employee_required
def employee_dashboard():
    conn = get_db()
    # Only fetch the currently logged-in employee — never expose other employees
    employee = conn.execute("SELECT * FROM employees WHERE id = ?", (session['employee_id'],)).fetchone()
    conn.close()
    return render_template("employee_dashboard.html", employee=employee)


# =========================
# APPLY LEAVE
# =========================

@app.route("/apply_leave/<int:employee_id>", methods=["GET", "POST"])
@employee_required
def apply_leave(employee_id):
    # Prevent employees from applying leave on behalf of others
    if employee_id != session.get('employee_id'):
        flash("Access denied. You can only apply leave for your own account.", "danger")
        return redirect(url_for("employee_dashboard"))
    conn = get_db()
    employee = conn.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
    if not employee:
        conn.close()
        flash("Employee not found.", "danger")
        return redirect(url_for("employee_dashboard"))
    if request.method == "POST":
        leave_type = request.form.get("leave_type", "").strip()
        start_date = request.form.get("start_date", "").strip()
        end_date = request.form.get("end_date", "").strip()
        reason = request.form.get("reason", "").strip()
        errors = []
        if not leave_type:
            errors.append("Leave type is required.")
        if not start_date or not end_date:
            errors.append("Start date and end date are required.")
        else:
            try:
                start = datetime.strptime(start_date, "%Y-%m-%d")
                end = datetime.strptime(end_date, "%Y-%m-%d")
                if end < start:
                    errors.append("End date cannot be earlier than start date.")
            except ValueError:
                errors.append("Invalid date format.")
        if len(reason) < 10:
            errors.append("Reason must contain at least 10 characters.")
        if errors:
            for error in errors:
                flash(error, "danger")
            conn.close()
            return render_template("apply_leave.html", employee=employee)
        conn.execute("""
            INSERT INTO leave_requests (employee_id, leave_type, start_date, end_date, reason)
            VALUES (?, ?, ?, ?, ?)
        """, (employee_id, leave_type, start_date, end_date, reason))
        conn.commit()
        conn.close()
        flash("Leave request submitted successfully!", "success")
        return redirect(url_for("my_leaves", employee_id=employee_id))
    conn.close()
    return render_template("apply_leave.html", employee=employee)


# =========================
# MY LEAVES
# =========================

@app.route("/my_leaves/<int:employee_id>")
@employee_required
def my_leaves(employee_id):
    # Prevent employees from viewing other employees' leave records
    if employee_id != session.get('employee_id'):
        flash("Access denied. You can only view your own leave records.", "danger")
        return redirect(url_for("employee_dashboard"))
    conn = get_db()
    employee = conn.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
    if not employee:
        conn.close()
        flash("Employee not found.", "danger")
        return redirect(url_for("employee_dashboard"))
    leaves = conn.execute(
        "SELECT * FROM leave_requests WHERE employee_id = ? ORDER BY id DESC", (employee_id,)
    ).fetchall()
    conn.close()
    return render_template("my_leaves.html", employee=employee, leaves=leaves)


# =========================
# RUN APPLICATION
# =========================

if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
