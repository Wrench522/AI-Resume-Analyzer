import os, re, sqlite3, json
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from werkzeug.utils import secure_filename
from PyPDF2 import PdfReader
from docx import Document
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED_EXTENSIONS = {"pdf", "docx"}
DB_PATH = os.path.join(BASE_DIR, "resume_history.db")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-development-secret")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

SKILL_GROUPS = {
    "Programming": ["python", "java", "javascript", "typescript", "c", "c++", "c#", "php", "ruby", "go", "kotlin", "swift"],
    "Web Development": ["html", "css", "react", "angular", "vue", "flask", "django", "spring boot", "node.js", "express", "rest api"],
    "Databases": ["sql", "mysql", "postgresql", "sqlite", "mongodb", "redis", "oracle"],
    "Data & AI": ["machine learning", "deep learning", "nlp", "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "data analysis", "power bi", "tableau"],
    "Cloud & DevOps": ["aws", "azure", "google cloud", "docker", "kubernetes", "git", "github", "ci/cd", "linux"],
    "Testing & Security": ["testing", "pytest", "selenium", "jest", "postman", "cybersecurity", "owasp"],
    "Professional": ["communication", "teamwork", "leadership", "problem solving", "project management", "agile", "documentation"]
}
ALL_SKILLS = sorted({s for group in SKILL_GROUPS.values() for s in group}, key=len, reverse=True)

def init_db():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL, score INTEGER NOT NULL,
            job_title TEXT, created_at TEXT NOT NULL,
            skills TEXT NOT NULL, missing TEXT NOT NULL
        )""")
init_db()

def allowed_file(name):
    return "." in name and name.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text(path):
    ext = path.rsplit(".", 1)[1].lower()
    if ext == "pdf":
        reader = PdfReader(path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    doc = Document(path)
    return "\n".join(p.text for p in doc.paragraphs) + "\n" + "\n".join(
        " | ".join(cell.text for cell in row.cells)
        for table in doc.tables for row in table.rows
    )

def find_skills(text):
    lower = re.sub(r"\s+", " ", text.lower())
    found = []
    for skill in ALL_SKILLS:
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, lower):
            found.append(skill)
    return found

def analyze_resume(text, job_description=""):
    skills = find_skills(text)
    job_skills = find_skills(job_description) if job_description.strip() else []
    missing = [s for s in job_skills if s not in skills]
    matched = [s for s in job_skills if s in skills]
    words = re.findall(r"\b[\w+#.-]+\b", text)
    sections = {
        "Contact details": bool(re.search(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}", text)),
        "Professional summary": bool(re.search(r"\b(summary|profile|objective)\b", text, re.I)),
        "Work experience": bool(re.search(r"\b(experience|employment|work history)\b", text, re.I)),
        "Education": bool(re.search(r"\b(education|academic|qualification)\b", text, re.I)),
        "Skills section": bool(re.search(r"\b(skills|technical skills|core competencies)\b", text, re.I)),
        "Projects": bool(re.search(r"\b(projects|portfolio)\b", text, re.I)),
    }
    section_score = sum(sections.values()) / len(sections) * 30
    skill_score = min(len(skills) / 12, 1) * 30
    length_score = 20 if 250 <= len(words) <= 900 else (12 if 120 <= len(words) < 250 or 900 < len(words) <= 1200 else 5)
    action_terms = ["developed", "built", "implemented", "managed", "improved", "designed", "created", "led", "optimized", "delivered"]
    action_score = min(sum(text.lower().count(x) for x in action_terms) / 6, 1) * 10
    job_score = (len(matched) / len(job_skills) * 10) if job_skills else 0
    score = round(min(100, section_score + skill_score + length_score + action_score + job_score))
    tips = []
    if not sections["Contact details"]: tips.append("Add a professional email address and a reliable phone number.")
    if not sections["Professional summary"]: tips.append("Add a concise 2–4 line professional summary tailored to the role.")
    if not sections["Work experience"]: tips.append("Include relevant work experience, internships or practical experience.")
    if not sections["Education"]: tips.append("Add your education, qualification and completion dates.")
    if not sections["Skills section"]: tips.append("Create a clearly labelled skills section using role-relevant terms.")
    if not sections["Projects"]: tips.append("Include practical projects and explain your contribution and results.")
    if len(words) < 250: tips.append("Your resume appears short. Add relevant achievements, project details and measurable outcomes where appropriate.")
    if len(words) > 900: tips.append("Consider reducing repetition and keeping the resume concise and easy to scan.")
    if not action_score: tips.append("Start achievement bullets with action verbs such as developed, implemented, improved or delivered.")
    if job_skills and missing: tips.append("If you genuinely have these capabilities, include the missing job-description keywords naturally: " + ", ".join(missing[:12]) + ".")
    if not tips: tips.append("Your resume has a good structure. Tailor its achievements and keywords to each role before applying.")
    return {
        "score": score, "skills": skills, "job_skills": job_skills,
        "matched": matched, "missing": missing, "sections": sections,
        "word_count": len(words), "tips": tips,
        "match_percent": round(len(matched) / len(job_skills) * 100) if job_skills else None
    }

@app.route("/")
def index():
    with sqlite3.connect(DB_PATH) as con:
        rows = con.execute("SELECT id, filename, score, job_title, created_at FROM analyses ORDER BY id DESC LIMIT 5").fetchall()
    return render_template("index.html", recent=rows)

@app.route("/analyze", methods=["POST"])
def analyze():
    file = request.files.get("resume")
    job_description = request.form.get("job_description", "").strip()
    job_title = request.form.get("job_title", "").strip()
    if not file or not file.filename:
        flash("Please choose a PDF or DOCX resume.", "error")
        return redirect(url_for("index"))
    if not allowed_file(file.filename):
        flash("Unsupported file type. Upload a PDF or DOCX file.", "error")
        return redirect(url_for("index"))
    filename = secure_filename(file.filename)
    stamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    path = os.path.join(UPLOAD_DIR, stamp + "_" + filename)
    file.save(path)
    try:
        text = extract_text(path)
        if len(text.strip()) < 40:
            raise ValueError("Very little text could be extracted. If this is a scanned PDF, use an OCR-enabled PDF first.")
        result = analyze_resume(text, job_description)
        with sqlite3.connect(DB_PATH) as con:
            cur = con.execute(
                "INSERT INTO analyses(filename, score, job_title, created_at, skills, missing) VALUES(?,?,?,?,?,?)",
                (filename, result["score"], job_title or "General analysis",
                 datetime.now().strftime("%Y-%m-%d %H:%M"), json.dumps(result["skills"]), json.dumps(result["missing"]))
            )
            analysis_id = cur.lastrowid
        return render_template("results.html", result=result, filename=filename, job_title=job_title, analysis_id=analysis_id)
    except Exception as exc:
        flash(f"Could not analyze this file: {exc}", "error")
        return redirect(url_for("index"))
    finally:
        try: os.remove(path)
        except OSError: pass

@app.route("/history")
def history():
    with sqlite3.connect(DB_PATH) as con:
        rows = con.execute("SELECT id, filename, score, job_title, created_at, skills, missing FROM analyses ORDER BY id DESC").fetchall()
    return render_template("history.html", rows=rows)

@app.route("/report/<int:analysis_id>")
def report(analysis_id):
    with sqlite3.connect(DB_PATH) as con:
        row = con.execute("SELECT filename, score, job_title, created_at, skills, missing FROM analyses WHERE id=?", (analysis_id,)).fetchone()
    if not row:
        flash("Analysis report not found.", "error")
        return redirect(url_for("history"))
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    y = height - 55
    pdf.setTitle("Resume Analysis Report")
    pdf.setFont("Helvetica-Bold", 18); pdf.drawString(50, y, "AI Resume Analyzer")
    y -= 35
    pdf.setFont("Helvetica", 11)
    lines = [
        f"File: {row[0]}", f"Target role: {row[2]}", f"Date: {row[3]}",
        f"Resume score: {row[1]}/100", "",
        "Detected skills: " + (", ".join(json.loads(row[4])) or "None detected"),
        "Suggested keywords to review: " + (", ".join(json.loads(row[5])) or "No job-specific gaps recorded")
    ]
    for line in lines:
        if y < 65: pdf.showPage(); y = height - 55; pdf.setFont("Helvetica", 11)
        pdf.drawString(50, y, line[:110]); y -= 22
    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(50, 40, "Automated guidance only. Review all suggestions for accuracy before editing your resume.")
    pdf.save(); buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="resume_analysis_report.pdf", mimetype="application/pdf")

@app.errorhandler(413)
def too_large(_):
    flash("File is too large. Maximum upload size is 8 MB.", "error")
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
