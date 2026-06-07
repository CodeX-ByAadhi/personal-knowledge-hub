from flask import Flask, render_template, request, redirect, url_for, g
import sqlite3
from datetime import datetime

app = Flask(__name__)
DATABASE = "knowledge_hub.db"

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            tags TEXT,
            category TEXT,
            summary TEXT,
            created_at TEXT
        )
    """)
    db.commit()

def generate_summary(content):
    words = content.split()
    if len(words) <= 25:
        return content
    return " ".join(words[:25]) + "..."

@app.before_request
def before_request():
    init_db()

@app.route("/")
def dashboard():
    db = get_db()
    notes = db.execute("SELECT * FROM notes ORDER BY id DESC LIMIT 5").fetchall()
    total_notes = db.execute("SELECT COUNT(*) AS count FROM notes").fetchone()["count"]
    total_categories = db.execute("SELECT COUNT(DISTINCT category) AS count FROM notes").fetchone()["count"]
    total_tags = db.execute("SELECT tags FROM notes").fetchall()
    tag_count = 0
    for row in total_tags:
        if row["tags"]:
            tag_count += len([t.strip() for t in row["tags"].split(",") if t.strip()])
    return render_template("dashboard.html", notes=notes, total_notes=total_notes,
                           total_categories=total_categories, tag_count=tag_count)

@app.route("/notes")
def notes():
    query = request.args.get("q", "")
    db = get_db()
    if query:
        search = f"%{query}%"
        notes = db.execute("""
            SELECT * FROM notes
            WHERE title LIKE ? OR content LIKE ? OR tags LIKE ? OR category LIKE ?
            ORDER BY id DESC
        """, (search, search, search, search)).fetchall()
    else:
        notes = db.execute("SELECT * FROM notes ORDER BY id DESC").fetchall()
    return render_template("notes.html", notes=notes, query=query)

@app.route("/add", methods=["GET", "POST"])
def add_note():
    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]
        tags = request.form["tags"]
        category = request.form["category"]
        summary = generate_summary(content)
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
        db = get_db()
        db.execute("""
            INSERT INTO notes (title, content, tags, category, summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (title, content, tags, category, summary, created_at))
        db.commit()
        return redirect(url_for("notes"))
    return render_template("add_note.html")

@app.route("/view/<int:note_id>")
def view_note(note_id):
    db = get_db()
    note = db.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    return render_template("view_note.html", note=note)

@app.route("/delete/<int:note_id>")
def delete_note(note_id):
    db = get_db()
    db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    db.commit()
    return redirect(url_for("notes"))

@app.route("/seed")
def seed():
    db = get_db()
    db.execute("DELETE FROM notes")
    sample_notes = [
        ("Spring Boot Notes", "Spring Boot is a Java framework used to build production-ready web applications and REST APIs with minimal configuration. It supports embedded servers, dependency injection, Spring Data JPA, and simplified project setup.", "java, spring boot, backend", "Java", "Spring Boot helps build Java web applications quickly with REST APIs and database integration."),
        ("MySQL Joins Revision", "SQL joins are used to combine rows from two or more tables based on related columns. INNER JOIN returns matching records, LEFT JOIN returns all records from the left table, and RIGHT JOIN returns all records from the right table.", "sql, database, joins", "Database", "SQL joins combine data from multiple tables using related columns."),
        ("Flask File Upload", "Flask handles uploaded files using request.files. The file can be validated, renamed securely, and saved to an upload folder. File upload is useful for resumes, images, documents, and media processing projects.", "python, flask, file upload", "Python", "Flask uses request.files to manage uploaded files safely."),
        ("REST API Concepts", "A REST API allows communication between client and server using HTTP methods such as GET, POST, PUT, and DELETE. REST APIs usually return data in JSON format and are widely used in backend development.", "rest api, backend, json", "Backend", "REST APIs use HTTP methods to exchange data between applications."),
        ("Interview Preparation", "For software interviews, focus on Java basics, OOP concepts, SQL queries, Spring Boot, Git, REST APIs, and project explanation. Practice explaining each GitHub project clearly with features and technologies used.", "interview, placement, career", "Career", "Interview preparation should focus on core skills and project explanation.")
    ]
    for title, content, tags, category, summary in sample_notes:
        db.execute("""
            INSERT INTO notes (title, content, tags, category, summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (title, content, tags, category, summary, datetime.now().strftime("%Y-%m-%d %H:%M")))
    db.commit()
    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    app.run(debug=True)
