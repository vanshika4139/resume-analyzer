import os, json, datetime, tempfile
from io import BytesIO
from functools import wraps
import jwt
from flask import Flask, request, jsonify, g, send_file, send_from_directory
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from nlp import extract_text, analyze
from report import build_report

app = Flask(__name__)
CORS(app)
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///resume_analyzer.db")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
SECRET = os.getenv("SECRET_KEY", "change-this-secret")
db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)


class Analysis(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    filename = db.Column(db.String(200))
    job_title = db.Column(db.String(120))
    score = db.Column(db.Float)
    result_json = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)


def token_for(user):
    exp = datetime.datetime.utcnow() + datetime.timedelta(days=2)
    return jwt.encode({"uid": user.id, "exp": exp}, SECRET, algorithm="HS256")


def auth(f):
    @wraps(f)
    def wrapper(*a, **kw):
        h = request.headers.get("Authorization", "")
        try:
            data = jwt.decode(h.replace("Bearer ", ""), SECRET, algorithms=["HS256"])
            g.user = db.session.get(User, data["uid"])
            if not g.user: raise ValueError
        except Exception:
            return jsonify(error="Please log in again."), 401
        return f(*a, **kw)
    return wrapper


@app.post("/api/register")
def register():
    d = request.get_json(force=True)
    name, email, pw = d.get("name", "").strip(), d.get("email", "").strip().lower(), d.get("password", "")
    if not name or "@" not in email or len(pw) < 6:
        return jsonify(error="Enter a name, a valid email and a password of 6+ characters."), 400
    if User.query.filter_by(email=email).first():
        return jsonify(error="This email is already registered."), 409
    u = User(name=name, email=email, password_hash=generate_password_hash(pw))
    db.session.add(u); db.session.commit()
    return jsonify(token=token_for(u), name=u.name), 201


@app.post("/api/login")
def login():
    d = request.get_json(force=True)
    u = User.query.filter_by(email=d.get("email", "").strip().lower()).first()
    if not u or not check_password_hash(u.password_hash, d.get("password", "")):
        return jsonify(error="Wrong email or password."), 401
    return jsonify(token=token_for(u), name=u.name)


@app.post("/api/analyze")
@auth
def analyze_route():
    f = request.files.get("resume")
    jd = request.form.get("job_description", "").strip()
    title = request.form.get("job_title", "").strip() or "Untitled role"
    if not f or not jd:
        return jsonify(error="Upload a resume and paste a job description."), 400
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in (".pdf", ".docx", ".txt"):
        return jsonify(error="Only PDF, DOCX or TXT files are supported."), 400
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        f.save(tmp.name)
    try:
        text = extract_text(tmp.name)
    finally:
        os.unlink(tmp.name)
    if len(text.strip()) < 50:
        return jsonify(error="Could not read text from this file. Scanned resumes are not supported."), 422
    result = analyze(text, jd)
    row = Analysis(user_id=g.user.id, filename=f.filename, job_title=title,
                   score=result["score"], result_json=json.dumps(result))
    db.session.add(row); db.session.commit()
    result["id"] = row.id
    return jsonify(result)


@app.get("/api/history")
@auth
def history():
    rows = Analysis.query.filter_by(user_id=g.user.id).order_by(Analysis.created_at.desc()).all()
    return jsonify([{"id": r.id, "filename": r.filename, "job_title": r.job_title,
                     "score": r.score, "created_at": r.created_at.isoformat()} for r in rows])


@app.get("/api/history/<int:rid>")
@auth
def history_item(rid):
    r = Analysis.query.filter_by(id=rid, user_id=g.user.id).first_or_404()
    out = json.loads(r.result_json); out["id"] = r.id
    return jsonify(out)


@app.get("/api/history/<int:rid>/report")
@auth
def report(rid):
    r = Analysis.query.filter_by(id=rid, user_id=g.user.id).first_or_404()
    pdf = build_report(json.loads(r.result_json), r.job_title, r.filename, r.created_at)
    return send_file(BytesIO(pdf), mimetype="application/pdf", as_attachment=True,
                     download_name=f"resume-report-{rid}.pdf")


@app.delete("/api/history/<int:rid>")
@auth
def delete_item(rid):
    r = Analysis.query.filter_by(id=rid, user_id=g.user.id).first_or_404()
    db.session.delete(r); db.session.commit()
    return jsonify(ok=True)


DIST = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"))


@app.get("/", defaults={"path": ""})
@app.get("/<path:path>")
def frontend(path):
    """Serve the built React app (used in production / Docker)."""
    if path.startswith("api/"):
        return jsonify(error="Not found"), 404
    if not os.path.isfile(os.path.join(DIST, "index.html")):
        return "Frontend not built. Run the React dev server (npm run dev) or build it with npm run build.", 404
    if path and os.path.isfile(os.path.join(DIST, path)):
        return send_from_directory(DIST, path)
    return send_from_directory(DIST, "index.html")


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "1") == "1", port=int(os.getenv("PORT", 5000)))
