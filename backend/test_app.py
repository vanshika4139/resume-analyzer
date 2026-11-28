import io, os, tempfile
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "t.db")
from app import app

RESUME = b"""Vanshika
vanshika@example.com 9876543210
Education: BCA, Graphic Era Deemed to be University
Skills: Python, Flask, React, Node.js, MySQL, MongoDB, Docker, Git, REST API
Projects: Real-time chat app using Socket.io and MongoDB. Placement tracker using Flask, MySQL and Redis.
Experience: 6 months internship building web applications."""
JD = "We need a developer with Python, Flask, React, PostgreSQL, Docker, AWS, Kubernetes and REST API experience."

def test_flow():
    c = app.test_client()
    r = c.post("/api/register", json={"name": "T", "email": "t@x.com", "password": "secret1"})
    assert r.status_code == 201
    h = {"Authorization": "Bearer " + r.get_json()["token"]}
    r = c.post("/api/analyze", headers=h, content_type="multipart/form-data",
               data={"resume": (io.BytesIO(RESUME), "r.txt"), "job_description": JD, "job_title": "Dev"})
    d = r.get_json(); print(d["score"], d["matched_skills"], d["missing_skills"])
    assert r.status_code == 200 and "python" in d["matched_skills"] and "aws" in d["missing_skills"]
    assert len(c.get("/api/history", headers=h).get_json()) == 1
    rep = c.get(f"/api/history/{d['id']}/report", headers=h)
    assert rep.status_code == 200 and rep.data[:4] == b"%PDF"
    assert c.get("/api/history").status_code == 401


def test_experience_and_c_language():
    from nlp import experience_months, extract_skills
    cv = ("EXPERIENCE\nAI Intern | Codevocado   7 Aug 2026 \u2013 7 Nov 2026\n- built things\n"
          "CERTIFICATIONS\nAnalytics Vidhya  Aug 2025 \u2013 Oct 2025\n")
    assert experience_months(cv) == 3
    assert "c" in extract_skills("Programming Languages  C, C++, Java") and "c" not in extract_skills("Vitamin c and java")
    assert experience_months("I did a 6 months internship") == 6
