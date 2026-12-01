import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_file, abort, Response
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from config import Config
from modules.database import init_db, query_db, execute_db
from modules.documents import extract_text
from modules.nlp_engine import summarize, keywords, make_questions, answer_from_text
from modules.speech_to_text import transcribe_audio
from modules.text_to_speech import synthesize_speech
from modules.reports import create_lecture_pdf

app = Flask(__name__)
app.config.from_object(Config)
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
with app.app_context():
    init_db()

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def roles_required(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if session.get("role") not in roles:
                abort(403)
            return fn(*args, **kwargs)
        return wrapped
    return deco

@app.context_processor
def inject_user():
    return {"current_user": session.get("name"), "current_role": session.get("role")}

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("landing.html")

PORTAL_META = {
    "student": {
        "tag": "STUDENT PORTAL",
        "title": "Accessible learning workspace",
        "subtitle": "View published lectures, read AI summaries, and use live captions & OCR.",
        "login_endpoint": "student_login",
        "register_endpoint": "student_register",
    },
    "teacher": {
        "tag": "TEACHER PORTAL",
        "title": "Classroom management workspace",
        "subtitle": "Create lectures, capture live speech captions, and generate AI notes & PDFs.",
        "login_endpoint": "teacher_login",
        "register_endpoint": "teacher_register",
    },
    "admin": {
        "tag": "ADMIN PORTAL",
        "title": "Platform administration",
        "subtitle": "Manage user roles, classroom accounts, and published lectures.",
        "login_endpoint": "admin_login",
        "register_endpoint": None,
    },
}

def _handle_register(portal=None):
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = portal if portal in ("student", "teacher") else request.form.get("role", "student")
        if role not in ("teacher", "student"):
            role = "student"
        retry_endpoint = PORTAL_META[portal]["register_endpoint"] if portal in ("student", "teacher") else "register"
        if not name or not email or len(password) < 8:
            flash("Enter your name, a valid email and a password of at least 8 characters.", "error")
            return redirect(url_for(retry_endpoint))
        if query_db("SELECT id FROM users WHERE email=?", [email], one=True):
            flash("An account with this email already exists.", "error")
            return redirect(url_for(retry_endpoint))
        execute_db("INSERT INTO users(name,email,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                   [name, email, generate_password_hash(password), role, datetime.utcnow().isoformat()])
        flash("Account created. You can now sign in.", "success")
        next_endpoint = PORTAL_META[portal]["login_endpoint"] if portal in ("student", "teacher") else "login"
        return redirect(url_for(next_endpoint))
    default_role = portal if portal in ("student", "teacher") else request.args.get("role", "student")
    if default_role not in ("student", "teacher"):
        default_role = "student"
    return render_template("auth.html", mode="register", portal=portal,
                           portal_meta=PORTAL_META.get(portal), default_role=default_role)

def _handle_login(portal=None):
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = query_db("SELECT * FROM users WHERE email=?", [email], one=True)
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            if portal and user["role"] != portal:
                portal_names = {"student": "Student Portal", "teacher": "Teacher Portal", "admin": "Admin Sign In"}
                flash(f"This account is registered as a {user['role'].title()}. Please use the {portal_names[user['role']]}.", "error")
                return render_template("auth.html", mode="login", portal=portal, portal_meta=PORTAL_META.get(portal))
            session.clear()
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            if user["role"] == "student":
                return redirect(url_for("student_dashboard"))
            if user["role"] == "teacher":
                return redirect(url_for("teacher_dashboard"))
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "error")
    return render_template("auth.html", mode="login", portal=portal, portal_meta=PORTAL_META.get(portal))

def _render_dashboard():
    if session["role"] == "admin":
        users = query_db("SELECT id,name,email,role,created_at FROM users ORDER BY id DESC")
        lectures = query_db("""SELECT l.*,u.name AS teacher_name FROM lectures l
                              LEFT JOIN users u ON u.id=l.teacher_id ORDER BY l.id DESC LIMIT 12""")
    elif session["role"] == "teacher":
        users = []
        lectures = query_db("SELECT * FROM lectures WHERE teacher_id=? ORDER BY id DESC", [session["user_id"]])
    else:
        users = []
        lectures = query_db("""SELECT l.*,u.name AS teacher_name FROM lectures l
                              LEFT JOIN users u ON u.id=l.teacher_id
                              WHERE l.is_published=1 ORDER BY l.id DESC""")
    counts = {
        "users": query_db("SELECT COUNT(*) AS n FROM users", one=True)["n"],
        "lectures": query_db("SELECT COUNT(*) AS n FROM lectures", one=True)["n"],
        "mine": query_db("SELECT COUNT(*) AS n FROM lectures WHERE teacher_id=?", [session["user_id"]], one=True)["n"],
        "published": query_db("SELECT COUNT(*) AS n FROM lectures WHERE is_published=1", one=True)["n"],
    }
    return render_template("dashboard.html", lectures=lectures, users=users, counts=counts)

@app.route("/register", methods=["GET", "POST"])
def register():
    return _handle_register()

@app.route("/login", methods=["GET", "POST"])
def login():
    return _handle_login()

@app.route("/student/login", methods=["GET", "POST"])
def student_login():
    return _handle_login("student")

@app.route("/student/register", methods=["GET", "POST"])
def student_register():
    return _handle_register("student")

@app.route("/teacher/login", methods=["GET", "POST"])
def teacher_login():
    return _handle_login("teacher")

@app.route("/teacher/register", methods=["GET", "POST"])
def teacher_register():
    return _handle_register("teacher")

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    return _handle_login("admin")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    return _render_dashboard()

@app.route("/student/dashboard")
@roles_required("student")
def student_dashboard():
    return _render_dashboard()

@app.route("/teacher/dashboard")
@roles_required("teacher", "admin")
def teacher_dashboard():
    return _render_dashboard()

@app.route("/classroom")
@login_required
def classroom():
    return render_template("classroom.html")

@app.route("/lectures/create", methods=["POST"])
@roles_required("teacher", "admin")
def create_lecture():
    title = request.form.get("title", "Untitled lecture").strip()[:160]
    language = request.form.get("language", "en-IN")
    cur = execute_db("""INSERT INTO lectures(title,language,transcript,summary,teacher_id,is_published,created_at)
                        VALUES(?,?,?,?,?,?,?)""",
                     [title, language, "", "", session["user_id"], 1, datetime.utcnow().isoformat()])
    return redirect(url_for("lecture_detail", lecture_id=cur))


@app.route("/api/lectures", methods=["POST"])
@roles_required("teacher", "admin")
def api_create_lecture():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "Live classroom lecture").strip()[:160]
    language = data.get("language", "en-IN")
    transcript = (data.get("transcript") or "").strip()
    if not transcript:
        return jsonify(error="Transcript is empty"), 400
    summary = summarize(transcript)
    cur = execute_db("""INSERT INTO lectures(title,language,transcript,summary,teacher_id,is_published,created_at)
                        VALUES(?,?,?,?,?,?,?)""",
                     [title, language, transcript, summary, session["user_id"], 1, datetime.utcnow().isoformat()])
    return jsonify(ok=True, lecture_id=cur, redirect=url_for("lecture_detail", lecture_id=cur))

@app.route("/api/lectures/<int:lecture_id>/transcript", methods=["POST"])
@login_required
def save_transcript(lecture_id):
    lecture = query_db("SELECT * FROM lectures WHERE id=?", [lecture_id], one=True)
    if not lecture:
        return jsonify(error="Lecture not found"), 404
    if session["role"] not in ("admin", "teacher") or (session["role"] == "teacher" and lecture["teacher_id"] != session["user_id"]):
        return jsonify(error="Not permitted"), 403
    data = request.get_json(silent=True) or {}
    transcript = (data.get("transcript") or "").strip()
    if not transcript:
        return jsonify(error="Transcript is empty"), 400
    execute_db("UPDATE lectures SET transcript=?,summary=? WHERE id=?",
               [transcript, summarize(transcript), lecture_id])
    return jsonify(ok=True, summary=summarize(transcript), keywords=keywords(transcript))

@app.route("/lectures/<int:lecture_id>")
@login_required
def lecture_detail(lecture_id):
    lecture = query_db("""SELECT l.*,u.name AS teacher_name FROM lectures l
                          LEFT JOIN users u ON u.id=l.teacher_id WHERE l.id=?""", [lecture_id], one=True)
    if not lecture:
        abort(404)
    if session["role"] == "teacher" and lecture["teacher_id"] != session["user_id"]:
        abort(403)
    if session["role"] == "student" and not lecture["is_published"]:
        abort(403)
    return render_template("lecture.html", lecture=lecture,
                           words=keywords(lecture["transcript"] or ""),
                           questions=make_questions(lecture["transcript"] or ""))

@app.route("/api/assistant", methods=["POST"])
@login_required
def assistant():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    question = data.get("question", "")
    return jsonify(answer=answer_from_text(text, question))

@app.route("/documents", methods=["GET", "POST"])
@login_required
def documents():
    extracted = None
    if request.method == "POST":
        f = request.files.get("document")
        if not f or not f.filename:
            flash("Choose a document first.", "error")
        else:
            name = secure_filename(f.filename)
            ext = os.path.splitext(name)[1].lower()
            if ext not in app.config["ALLOWED_EXTENSIONS"]:
                flash("Supported formats: PDF, DOCX, TXT, PNG, JPG and JPEG.", "error")
            else:
                path = os.path.join(app.config["UPLOAD_FOLDER"], name)
                f.save(path)
                try:
                    extracted = extract_text(path)
                except Exception as e:
                    flash("Could not extract text: " + str(e), "error")
                finally:
                    try: os.remove(path)
                    except OSError: pass
    return render_template("documents.html", extracted=extracted)

@app.route("/api/transcribe", methods=["POST"])
@login_required
def api_transcribe():
    f = request.files.get("audio")
    if not f:
        return jsonify(error="Audio file is required"), 400
    suffix = os.path.splitext(secure_filename(f.filename or "audio.webm"))[1] or ".webm"
    path = os.path.join(app.config["UPLOAD_FOLDER"], "audio_" + str(session["user_id"]) + suffix)
    f.save(path)
    try:
        result = transcribe_audio(path, request.form.get("language", "en"))
        return jsonify(result=result)
    except RuntimeError as e:
        return jsonify(error=str(e)), 503
    finally:
        try: os.remove(path)
        except OSError: pass

@app.route("/api/tts", methods=["POST"])
@login_required
def api_tts():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    language = data.get("language", "en-IN")
    try:
        speed = float(data.get("speed", 1.0))
    except (TypeError, ValueError):
        speed = 1.0
    if not text:
        return jsonify(error="Enter or extract some text first."), 400
    try:
        audio = synthesize_speech(text, language=language, speed=speed)
        return Response(audio, mimetype="audio/mpeg")
    except ValueError as e:
        return jsonify(error=str(e)), 400
    except Exception as e:
        return jsonify(error=str(e)), 503

@app.route("/lectures/<int:lecture_id>/report")
@login_required
def lecture_report(lecture_id):
    lecture = query_db("SELECT * FROM lectures WHERE id=?", [lecture_id], one=True)
    if not lecture:
        abort(404)
    if session["role"] == "teacher" and lecture["teacher_id"] != session["user_id"]:
        abort(403)
    path = create_lecture_pdf(lecture)
    return send_file(path, as_attachment=True, download_name=f"access_ai_lecture_{lecture_id}.pdf")

@app.route("/admin/users")
@roles_required("admin")
def admin_users():
    users = query_db("SELECT id,name,email,role,created_at FROM users ORDER BY id DESC")
    return render_template("users.html", users=users)

@app.route("/admin/users/<int:user_id>/role", methods=["POST"])
@roles_required("admin")
def change_role(user_id):
    role = request.form.get("role")
    if role in ("admin", "teacher", "student") and user_id != session["user_id"]:
        execute_db("UPDATE users SET role=? WHERE id=?", [role, user_id])
    return redirect(url_for("admin_users"))

@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="You do not have permission to access this page."), 403

@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, message="The requested page could not be found."), 404

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
