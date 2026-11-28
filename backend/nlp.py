"""Resume parsing, skill extraction, matching and gap analysis."""
import re, datetime
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from skills import SKILLS, resource_for

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?\d{10}")
EDU_WORDS = ["bca", "mca", "b.tech", "btech", "m.tech", "bsc", "b.sc", "msc", "m.sc", "bachelor", "master", "diploma", "phd", "mba"]
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
RANGE_RE = re.compile(r"([A-Za-z]{3,9})\.?\s+(\d{4})\s*(?:-|\u2013|\u2014|to)\s*(?:(?:\d{1,2}\s+)?([A-Za-z]{3,9})\.?\s+(\d{4})|(present|current|now|ongoing))", re.I)
HEADS = ["summary", "professional summary", "skills", "technical skills", "projects", "education", "certifications", "achievements"]
SECTIONS = ["education", "experience", "projects", "skills", "certifications", "achievements", "summary"]


def extract_text(path: str) -> str:
    low = path.lower()
    if low.endswith(".pdf"):
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            return "\n".join((p.extract_text() or "") for p in pdf.pages)
    if low.endswith(".docx"):
        import docx
        return "\n".join(p.text for p in docx.Document(path).paragraphs)
    if low.endswith(".txt"):
        with open(path, encoding="utf-8", errors="ignore") as f:
            return f.read()
    raise ValueError("Unsupported file type. Upload PDF, DOCX or TXT.")


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def extract_skills(text: str) -> list:
    t = clean(text)
    found = []
    # single-letter language 'C' needs a case-sensitive, separator-bounded match
    if re.search(r"(?:^|[\s,;|/(])C(?=[\s,;|/)]|$)", text):
        found.append("c")
    for skill, aliases in SKILLS.items():
        for a in set(aliases + [skill]):
            if re.search(r"(?<![\w+#.])" + re.escape(a) + r"(?![\w+#])", t):
                found.append(skill)
                break
    return sorted(found)


def experience_months(text: str) -> int:
    """Months of experience: sum of 'Mon YYYY - Mon YYYY' ranges inside the Experience section,
    falling back to phrases like '6 months' or '2 years'."""
    lines = [l.strip() for l in text.splitlines()]
    start = next((i for i, l in enumerate(lines) if l.lower().startswith(("experience", "work experience", "internship"))
                  and len(l) < 40), None)
    section = text
    if start is not None:
        end = next((i for i in range(start + 1, len(lines))
                    if len(lines[i]) < 45 and lines[i].lower().startswith(tuple(HEADS))), len(lines))
        section = "\n".join(lines[start:end])
    today, total = datetime.date.today(), 0
    for m1, y1, m2, y2, now in RANGE_RE.findall(section):
        a = MONTHS.get(m1[:3].lower())
        b = (today.month if now else MONTHS.get(m2[:3].lower()))
        if not a or not b:
            continue
        y2 = today.year if now else int(y2)
        months = (y2 - int(y1)) * 12 + (b - a)
        if 0 <= months <= 120:
            total += months
    if total == 0:
        best = 0
        for n, unit in re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*(years?|yrs?|months?)", clean(section)):
            best = max(best, int(float(n) * (12 if unit.startswith(("y",)) else 1)))
        total = best
    return total


def parse_resume(text: str) -> dict:
    t = clean(text)
    email = EMAIL_RE.search(text)
    phone = PHONE_RE.search(text)
    months = experience_months(text)
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return {
        "name": lines[0][:60] if lines else "",
        "email": email.group(0) if email else "",
        "phone": phone.group(0) if phone else "",
        "education": [w.upper() for w in EDU_WORDS if re.search(r"\b" + re.escape(w) + r"\b", t)],
        "experience_months": months,
        "years_experience": round(months / 12, 1),
        "sections_found": [s for s in SECTIONS if re.search(r"\b" + s + r"\b", t)],
        "skills": extract_skills(text),
        "word_count": len(t.split()),
    }


def match_score(resume_text: str, jd_text: str, matched: list, required: list) -> float:
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    tfidf = vec.fit_transform([clean(resume_text), clean(jd_text)])
    cos = float(cosine_similarity(tfidf[0], tfidf[1])[0][0])
    if not required:
        return round(min(1.0, cos * 2) * 100, 1)
    coverage = len(matched) / len(required)
    return round((0.7 * coverage + 0.3 * min(1.0, cos * 2)) * 100, 1)


def tips(parsed: dict, missing: list, score: float) -> list:
    out = []
    if not parsed["email"]: out.append("Add a professional email address at the top.")
    if not parsed["phone"]: out.append("Add a phone number.")
    for s in ["skills", "projects", "education"]:
        if s not in parsed["sections_found"]:
            out.append(f"Add a clear '{s.title()}' section so ATS software can find it.")
    if parsed["word_count"] < 150: out.append("Resume looks short. Describe projects with tools used and results.")
    if parsed["word_count"] > 900: out.append("Resume looks long. Keep it to one or two pages.")
    if missing: out.append("Build one small project using: " + ", ".join(missing[:3]) + ".")
    if score < 50: out.append("Rewrite bullet points to reuse the exact keywords from the job description.")
    return out


def analyze(resume_text: str, jd_text: str) -> dict:
    parsed = parse_resume(resume_text)
    required = extract_skills(jd_text)
    have = set(parsed["skills"])
    matched = [s for s in required if s in have]
    missing = [s for s in required if s not in have]
    score = match_score(resume_text, jd_text, matched, required)
    return {
        "score": score, "parsed": parsed, "required_skills": required,
        "matched_skills": matched, "missing_skills": missing,
        "extra_skills": sorted(have - set(required)),
        "resources": [resource_for(s) for s in missing],
        "tips": tips(parsed, missing, score),
    }
