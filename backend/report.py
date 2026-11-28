"""PDF report generator for an analysis result."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def _p(text, style):
    return Paragraph(escape(str(text)), style)


def build_report(result: dict, job_title: str, filename: str, created_at) -> bytes:
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], fontSize=20, textColor=colors.HexColor("#14213d"))
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=colors.HexColor("#2f4bff"), spaceBefore=12)
    body = ss["BodyText"]
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                            title="Resume Analysis Report")
    p = result["parsed"]
    story = [_p("Resume Analysis Report", h1), Spacer(1, 6)]

    meta = [["Job title", job_title], ["Resume file", filename], ["Date", created_at.strftime("%d %b %Y")],
            ["Candidate", p.get("name", "")], ["Email", p.get("email", "") or "-"], ["Phone", p.get("phone", "") or "-"],
            ["Education", ", ".join(p.get("education", [])) or "-"],
            ["Experience", f'{p.get("experience_months", 0)} months' if p.get("experience_months") else "not stated"],
            ["Match score", f'{result["score"]}%']]
    t = Table([[_p(a, body), _p(b, body)] for a, b in meta], colWidths=[4 * cm, 12 * cm])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dde2ee")),
                           ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f4f6fb")),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story += [t]

    def section(title, items):
        story.append(_p(title, h2))
        story.append(_p(", ".join(items) if items else "None", body))

    section(f'Matched skills ({len(result["matched_skills"])}/{len(result["required_skills"])})', result["matched_skills"])
    section("Missing skills", result["missing_skills"])
    section("Other skills in your resume", result["extra_skills"])

    story.append(_p("How to improve", h2))
    for tip in result["tips"] or ["No major issues found."]:
        story.append(_p("- " + tip, body))

    story.append(_p("Learn the missing skills", h2))
    for r in result["resources"] or []:
        story.append(Paragraph(f'{escape(r["skill"])}: <a href="{escape(r["video"])}" color="blue">video course</a>, '
                               f'<a href="{escape(r["docs"])}" color="blue">roadmap</a>', body))
    if not result["resources"]:
        story.append(_p("No skill gaps found.", body))

    doc.build(story)
    return buf.getvalue()
