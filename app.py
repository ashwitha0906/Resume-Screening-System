from re import search
from flask import Flask, render_template, request,redirect,Response
from flask import redirect
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
import sqlite3
from PyPDF2 import PdfReader

app = Flask(__name__)

UPLOAD_FOLDER = "resumes"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# SQLite Database Setup
conn = sqlite3.connect("resumes.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS resumes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT,
    score REAL,
    result TEXT
)
""")

conn.commit()

SKILLS_DB = [
    "Python",
    "Java",
    "SQL",
    "Machine Learning",
    "Data Analysis",
    "HTML",
    "CSS",
    "JavaScript",
    "React",
    "Django",
    "Flask",
    "C",
    "C++"
]

REQUIRED_SKILLS = [
    "Python",
    "SQL",
    "Flask",
    "Machine Learning"
]

@app.route("/", methods=["GET", "POST"])
def home():

    message = ""
    resume_text = ""
    found_skills = []

    score = 0
    matched_skills = 0
    result = ""

    matched_skill_list = []
    missing_skill_list = []

    if request.method == "POST":

        file = request.files["resume"]

        if file.filename != "":

            filepath = os.path.join(UPLOAD_FOLDER, file.filename)
            file.save(filepath)

            reader = PdfReader(filepath)

            for page in reader.pages:

                text = page.extract_text()

                if text:
                    resume_text += text

            # Find Skills
            for skill in SKILLS_DB:

                if skill.lower() in resume_text.lower():
                    found_skills.append(skill)

            # Match Required Skills
            for skill in REQUIRED_SKILLS:

                if skill in found_skills:

                    matched_skills += 1
                    matched_skill_list.append(skill)

                else:

                    missing_skill_list.append(skill)

            # Calculate Score
            score = (matched_skills / len(REQUIRED_SKILLS)) * 100

            # Predict Selection
            if score >= 60:
                result = "Selected"
            else:
                result = "Rejected"

            message = "Resume Uploaded Successfully!"

            # Save Result to Database
            cursor.execute(
                "INSERT INTO resumes (filename, score, result) VALUES (?, ?, ?)",
                (file.filename, score, result)
            )

            conn.commit()

    return render_template(
    "index.html",
    message=message,
    resume_text=resume_text,
    found_skills=found_skills,
    score=score,
    result=result,
    matched_skill_list=matched_skill_list,
    missing_skill_list=missing_skill_list
)

# ==========================
# DASHBOARD ROUTE (PHASE 14)
# ==========================

@app.route("/dashboard")
def dashboard():

    search = request.args.get("search", "")

    if search:

        cursor.execute(
            "SELECT * FROM resumes WHERE filename LIKE ? ORDER BY score DESC",
            ('%' + search + '%',)
        )

    else:

        cursor.execute(
            "SELECT * FROM resumes ORDER BY score DESC"
        )

    records = cursor.fetchall()

    # Generate Score Distribution Graph
    scores = []

    for row in records:
        scores.append(row[2])  # score column

    if scores:

        plt.figure(figsize=(10,5))

        plt.hist(scores, bins=5)

        plt.title("Resume Score Distribution")

        plt.xlabel("Score")

        plt.ylabel("Number of Candidates")

        plt.tight_layout()

        plt.savefig("static/score_distribution.png")

        plt.close()

    # Top Candidate
    cursor.execute(
        "SELECT filename, score FROM resumes ORDER BY score DESC LIMIT 1"
    )

    top_candidate = cursor.fetchone()

    # Statistics
    cursor.execute("SELECT COUNT(*) FROM resumes")
    total_resumes = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM resumes WHERE result='Selected'")
    selected_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM resumes WHERE result='Rejected'")
    rejected_count = cursor.fetchone()[0]

    return render_template(
        "dashboard.html",
        records=records,
        search=search,
        total_resumes=total_resumes,
        selected_count=selected_count,
        rejected_count=rejected_count,
        top_candidate=top_candidate
    )
  
@app.route("/delete/<int:id>")
def delete(id):

    cursor.execute(
        "DELETE FROM resumes WHERE id=?",
        (id,)
    )

    conn.commit()

    return redirect("/dashboard")

@app.route("/download_csv")
def download_csv():

    cursor.execute(
        "SELECT id, filename, score, result FROM resumes"
    )

    records = cursor.fetchall()

    csv_data = "ID,Filename,Score,Result\n"

    for row in records:

        csv_data += (
            f"{row[0]},"
            f"{row[1]},"
            f"{row[2]},"
            f"{row[3]}\n"
        )

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=resume_report.csv"
        }
    )

if __name__ == "__main__":
    app.run(debug=True)
