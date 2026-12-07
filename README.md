# ResumeIQ — AI Resume Analyzer

A responsive Flask web application that extracts resume text from PDF/DOCX files, detects skills, evaluates resume structure, compares skills against a pasted job description, and generates an improvement plan and downloadable PDF report.

## Features
- PDF and DOCX resume uploads (8 MB limit)
- Resume score out of 100 with a transparent heuristic
- Skill extraction across programming, web, database, data/AI, cloud, testing and professional categories
- Job description skill matching and missing keyword suggestions
- Resume section checks and improvement recommendations
- SQLite analysis history
- Downloadable PDF analysis summary
- Responsive UI and persistent dark mode

## Requirements
- Python 3.10+
- pip

## Run on Fedora / Linux
```bash
cd ai_resume_analyzer
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

## How scoring works
The score is a rule-based heuristic, not a machine-learning hiring prediction:
- Resume section coverage: up to 30 points
- Detected skills: up to 30 points
- Resume length: up to 20 points
- Action-oriented language: up to 10 points
- Job-description skill coverage: up to 10 points (when a job description is supplied)

## Notes and limitations
- Scanned/image-only PDFs may not contain extractable text. Run OCR on them before uploading.
- Skill detection uses a built-in vocabulary and may miss synonyms, context, or skills outside that list.
- Suggested missing keywords should only be added when they accurately reflect your experience.
- Uploaded files are deleted after processing. The local SQLite history stores the filename, score, detected skills and missing keywords, not the original resume text.
- This is an educational project, not a certified ATS or recruitment decision system.

## Project structure
```text
ai_resume_analyzer/
├── app.py
├── requirements.txt
├── README.md
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── results.html
│   └── history.html
├── static/
│   ├── css/style.css
│   └── js/app.js
└── uploads/
```

## GitHub
```bash
git init
git add .
git commit -m "Build AI Resume Analyzer"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/ai-resume-analyzer.git
git push -u origin main
```
