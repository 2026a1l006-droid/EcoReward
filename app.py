
import os
import json
import uuid
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from werkzeug.utils import secure_filename


# ==========================================
# 1. APP CONFIGURATION
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.join(BASE_DIR, "static")
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
UPLOAD_DIR = os.path.join(STATIC_DIR, "uploads")

USERS_FILE = os.path.join(INSTANCE_DIR, "users.json")
REPORTS_FILE = os.path.join(INSTANCE_DIR, "reports.json")

os.makedirs(INSTANCE_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(TEMPLATE_DIR, exist_ok=True)

app = Flask(
    __name__,
    template_folder=TEMPLATE_DIR,
    static_folder=STATIC_DIR
)

app.secret_key = os.environ.get(
    "SECRET_KEY", "ecoreward-demo-change-this-key"
)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


# ==========================================
# 2. JSON DATA FUNCTIONS
# ==========================================

def load_json(path, default):
    if not os.path.exists(path):
        return default

    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def load_users():
    return load_json(USERS_FILE, {})


def save_users(users):
    save_json(USERS_FILE, users)


def load_reports():
    return load_json(REPORTS_FILE, [])


def save_reports(reports):
    save_json(REPORTS_FILE, reports)


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


# ==========================================
# 3. LOGIN PROTECTION
# ==========================================

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "email" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


# ==========================================
# 4. HOME PAGE
# ==========================================

@app.route("/")
def home():
    return render_template("index.html")


# ==========================================
# 5. REGISTRATION
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("register"))

        users = load_users()

        if email in users:
            flash("This email is already registered.", "error")
            return redirect(url_for("register"))

        # Demo implementation.
        # For production, hash passwords using Werkzeug.
        users[email] = {
            "name": name,
            "email": email,
            "password": password,
            "points": 0
        }

        save_users(users)

        flash("Account created! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("login.html", register_mode=True)


# ==========================================
# 6. LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        users = load_users()
        user = users.get(email)

        if user and user.get("password") == password:
            session["email"] = email
            flash("Welcome to EcoReward!", "success")
            return redirect(url_for("dashboard"))

        flash("Incorrect email or password.", "error")
        return redirect(url_for("login"))

    return render_template("login.html", register_mode=False)


# ==========================================
# 7. DASHBOARD
# ==========================================

@app.route("/dashboard")
@login_required
def dashboard():

    email = session["email"]
    users = load_users()
    user = users.get(email)

    if not user:
        session.clear()
        return redirect(url_for("login"))

    reports = [
        report for report in load_reports()
        if report.get("email") == email
    ]

    reports.sort(
        key=lambda report: report.get("created_at", ""),
        reverse=True
    )

    return render_template(
        "dashboard.html",
        user=user,
        points=user.get("points", 0),
        reports=reports
    )


# ==========================================
# 8. WASTE REPORTING PAGE
# ==========================================

@app.route("/report", methods=["GET", "POST"])
@login_required
def report_waste():

    if request.method == "POST":

        location = request.form.get("location", "").strip()
        description = request.form.get("description", "").strip()
        photo = request.files.get("photo")

        if not location or not description:
            flash("Please enter the location and description.", "error")
            return redirect(url_for("report_waste"))

        if not photo or not photo.filename:
            flash("Please select a waste photo.", "error")
            return redirect(url_for("report_waste"))

        if not allowed_file(photo.filename):
            flash(
                "Upload a JPG, JPEG, PNG or WEBP image.",
                "error"
            )
            return redirect(url_for("report_waste"))

        # Generate a unique filename to avoid overwriting images.
        extension = photo.filename.rsplit(".", 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{extension}"

        photo_path = os.path.join(UPLOAD_DIR, filename)
        photo.save(photo_path)

        email = session["email"]
        users = load_users()
        user = users.get(email)

        if not user:
            if os.path.exists(photo_path):
                os.remove(photo_path)

            session.clear()
            return redirect(url_for("login"))

        report = {
            "id": uuid.uuid4().hex[:10],
            "email": email,
            "name": user.get("name", "EcoReward User"),
            "location": location,
            "description": description,
            "photo": filename,
            "status": "Pending Review",
            "created_at": datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        }

        reports = load_reports()
        reports.append(report)
        save_reports(reports)

        flash(
            "Your waste report was submitted successfully!",
            "success"
        )

        return redirect(url_for("my_reports"))

    return render_template("report.html")


# ==========================================
# 9. MY REPORTS
# ==========================================

@app.route("/my-reports")
@login_required
def my_reports():

    email = session["email"]

    reports = [
        report for report in load_reports()
        if report.get("email") == email
    ]

    reports.sort(
        key=lambda report: report.get("created_at", ""),
        reverse=True
    )

    return render_template(
        "report.html",
        reports=reports,
        history_only=True
    )


# ==========================================
# 10. DEMO POINTS BUTTON
# ==========================================

@app.route("/add_points", methods=["POST"])
@login_required
def add_points():

    users = load_users()
    email = session["email"]

    if email not in users:
        session.clear()
        return redirect(url_for("login"))

    # Demonstration only: these are not verified-report rewards.
    users[email]["points"] = users[email].get("points", 0) + 10
    save_users(users)

    flash("10 demo points added successfully!", "success")
    return redirect(url_for("dashboard"))


# ==========================================
# 11. LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()
    flash("You have been logged out.", "success")

    return redirect(url_for("home"))


# ==========================================
# 12. ERROR HANDLER
# ==========================================

@app.errorhandler(413)
def file_too_large(error):
    flash("Image is too large. Maximum size is 5 MB.", "error")
    return redirect(url_for("report_waste"))


# ==========================================
# 13. START APPLICATION
# ==========================================

if __name__ == "__main__":

    print("\n========== ECOREWARD ==========")
    print("Project folder:", BASE_DIR)

    for filename in ["index.html", "login.html", "dashboard.html",
                     "report.html"]:
        path = os.path.join(TEMPLATE_DIR, filename)
        print(f"{filename} exists:", os.path.isfile(path))

    print("Upload folder:", UPLOAD_DIR)
    print("===============================\n")

    # Render ke liye naya code yahan hai:
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)