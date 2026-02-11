from flask import Flask, request, redirect, session, render_template, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_session import Session
from argon2 import PasswordHasher
from functools import wraps
from werkzeug.utils import secure_filename
import os

app = Flask(__name__)

# --- 1. CONFIGURATION ---
app.secret_key = 'bdu_ultimate_secure_election_2025'
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///bdu_election.db"
app.config["SESSION_TYPE"] = "filesystem"
app.config["UPLOAD_FOLDER"] = 'static/uploads'

# Ensure upload directory exists
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# --- 2. EXTENSIONS ---
Session(app)
db = SQLAlchemy(app)
ph = PasswordHasher()

# --- 3. SECURITY DECORATORS ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "danger")
            return redirect(url_for("home"))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_role") != "admin":
            flash("Unauthorized Access!", "danger")
            return redirect(url_for("home"))
        return f(*args, **kwargs)
    return decorated_function

# --- 4. DATABASE MODELS ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(255))
    role = db.Column(db.String(10)) # 'admin' or 'voter'

class Candidate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, unique=True, nullable=False)
    name = db.Column(db.String(100))
    department = db.Column(db.String(50))
    gpa = db.Column(db.Float)
    slogan = db.Column(db.String(200))
    photo = db.Column(db.String(100), default="default.png")
    status = db.Column(db.String(20), default="Pending")

class Vote(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    voter_id = db.Column(db.Integer, unique=True)
    candidate_id = db.Column(db.Integer)

# --- 5. INITIALIZATION ---
def init_system():
    with app.app_context():
        db.create_all() 
        if not User.query.filter_by(role='admin').first():
            admin = User(
                student_id="ADMIN001", name="Head Admin",
                email="admin@bdu.edu.et", password=ph.hash("admin123"), role="admin"
            )
            db.session.add(admin)
            db.session.commit()

# --- 6. AUTHENTICATION ROUTES ---
@app.route("/")
def home():
    return render_template("home.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        sid = request.form.get("sid").strip().upper()
        if User.query.filter_by(student_id=sid).first():
            flash("ID already exists.", "danger")
            return redirect(url_for("register"))
        new_user = User(
            student_id=sid, name=request.form.get("name"),
            email=request.form.get("email"), 
            password=ph.hash(request.form.get("pw")), role="voter"
        )
        db.session.add(new_user)
        db.session.commit()
        flash("Registration successful! Please login.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/admin/register", methods=["GET", "POST"])
def admin_register():
    if request.method == "POST":
        sid = request.form.get("sid").strip().upper()
        if User.query.filter_by(student_id=sid).first():
            flash("Admin ID already exists.", "danger")
            return redirect(url_for("admin_register"))
        new_admin = User(
            student_id=sid, name=request.form.get("name"),
            email=request.form.get("email"), 
            password=ph.hash(request.form.get("pw")), role="admin"
        )
        db.session.add(new_admin)
        db.session.commit()
        flash("New Admin created successfully!", "success")
        return redirect(url_for("admin_login"))
    return render_template("admin_register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        sid = request.form.get("sid").strip().upper()
        user = User.query.filter_by(student_id=sid, role="voter").first()
        try:
            if user and ph.verify(user.password, request.form.get("pw")):
                session["user_id"] = user.id
                session["user_role"] = "voter"
                return redirect(url_for("dashboard"))
        except: pass
        flash("Invalid Credentials", "danger")
    return render_template("login.html")

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        sid = request.form.get("sid").strip().upper()
        user = User.query.filter_by(student_id=sid, role="admin").first()
        try:
            if user and ph.verify(user.password, request.form.get("pw")):
                session["user_id"] = user.id
                session["user_role"] = "admin"
                return redirect(url_for("dashboard"))
        except: pass
        flash("Invalid Admin Credentials", "danger")
    return render_template("admin_login.html")

# --- 7. DASHBOARDS ---
@app.route("/dashboard")
@login_required
def dashboard():
    if session["user_role"] == "admin":
        pending = Candidate.query.filter_by(status="Pending").all()
        approved = Candidate.query.filter_by(status="Approved").all()
        students = User.query.filter_by(role="voter").all()
        total_votes = Vote.query.count()
        return render_template("admin_dashboared.html", pending=pending, approved=approved, students=students, total_votes=total_votes)
    
    user_app = Candidate.query.filter_by(user_id=session["user_id"]).first()
    candidates = Candidate.query.filter_by(status="Approved").all()
    has_voted = Vote.query.filter_by(voter_id=session["user_id"]).first()
    return render_template("election.html", candidates=candidates, has_voted=has_voted, user_app=user_app)

# --- 8. CANDIDATE MANAGEMENT ---
@app.route("/apply", methods=["GET", "POST"])
@login_required
def apply():
    if request.method == "POST":
        if Candidate.query.filter_by(user_id=session["user_id"]).first():
            flash("You have already applied!", "warning")
            return redirect(url_for("dashboard"))

        file = request.files.get('photo')
        filename = "default.png"
        if file and file.filename != '':
            filename = secure_filename(f"cand_{session['user_id']}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        new_cand = Candidate(
            user_id=session["user_id"],
            name=User.query.get(session["user_id"]).name,
            department=request.form.get("dept"),
            gpa=float(request.form.get("gpa")),
            slogan=request.form.get("slogan"),
            photo=filename
        )
        db.session.add(new_cand)
        db.session.commit()
        flash("Application submitted for approval.", "success")
        return redirect(url_for("dashboard"))
    return render_template("candidate.html")

# --- 9. VOTING & RESULTS ---
@app.route("/vote/<int:can_id>", methods=["POST"])
@login_required
def vote(can_id):
    if Vote.query.filter_by(voter_id=session["user_id"]).first():
        flash("You have already voted!", "warning")
        return redirect(url_for("dashboard"))
    
    new_vote = Vote(voter_id=session["user_id"], candidate_id=can_id)
    db.session.add(new_vote)
    db.session.commit()
    flash("Vote cast successfully!", "success")
    return redirect(url_for("results"))

@app.route("/results")
def results():
    candidates = Candidate.query.filter_by(status="Approved").all()
    results_data = []
    for c in candidates:
        results_data.append({
            'name': c.name, 
            'votes': Vote.query.filter_by(candidate_id=c.id).count(),
            'photo': c.photo,
            'dept': c.department
        })

    results_data = sorted(results_data, key=lambda x: x['votes'], reverse=True)
    max_votes = results_data[0]['votes'] if results_data else 0
    winner = results_data[0] if (results_data and max_votes > 0) else None

    return render_template("results.html", results=results_data, max_votes=max_votes, winner=winner)

# --- 10. ADMIN ACTIONS ---
@app.route("/admin/approve/<int:can_id>")
@admin_required
def approve(can_id):
    c = Candidate.query.get(can_id)
    if c: c.status = "Approved"; db.session.commit()
    flash("Candidate Approved!", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/reject/<int:can_id>")
@admin_required
def reject(can_id):
    c = Candidate.query.get(can_id)
    if c: db.session.delete(c); db.session.commit()
    flash("Application Rejected", "info")
    return redirect(url_for("dashboard"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

if __name__ == "__main__":
    init_system()
    app.run(host='0.0.0.0', port=5001, debug=True)
    


