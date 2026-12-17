import hashlib
import hmac
import re
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path

from models import Category, Response, StatusHistory, STATUSES, TYPES


def now():
    return datetime.now().isoformat(timespec="seconds")


class Database:
    def __init__(self, path=Path(__file__).with_name("complaints.db")):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS users(
                username TEXT PRIMARY KEY, department TEXT NOT NULL, role TEXT NOT NULL,
                salt TEXT NOT NULL, digest TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS categories(name TEXT PRIMARY KEY, keywords TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS complaints(
                id INTEGER PRIMARY KEY, ref TEXT UNIQUE, student TEXT REFERENCES users,
                kind TEXT, subject TEXT, description TEXT, service TEXT,
                category TEXT REFERENCES categories, department TEXT, assignee TEXT REFERENCES users,
                status TEXT, created TEXT, resolved TEXT);
            CREATE TABLE IF NOT EXISTS history(
                id INTEGER PRIMARY KEY, complaint INTEGER REFERENCES complaints,
                time TEXT, author TEXT REFERENCES users, status TEXT, comment TEXT,
                department TEXT, assignee TEXT, category TEXT);
        """)

    def rows(self, sql, args=()):
        return [dict(row) for row in self.conn.execute(sql, args)]

    def add_user(self, person, role, password):
        if role not in ("student", "staff", "admin") or not person.department.strip():
            raise ValueError("Choose a department and valid role.")
        if role == "student" and not re.fullmatch(r"\d{2}-\d{6}-\d{3}", person.username):
            raise ValueError("Use a student ID like 01-123456-001.")
        if not person.username.strip() or len(password) < 8:
            raise ValueError("Enter a username and a password of at least eight characters.")
        salt = secrets.token_hex(16)
        with self.conn:
            self.conn.execute("INSERT INTO users VALUES(?,?,?,?,?)",
                              (person.username, person.department, role, salt, self.digest(password, salt)))

    @staticmethod
    def digest(password, salt):
        return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200000).hex()

    def login(self, username, password):
        row = self.conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if row and hmac.compare_digest(self.digest(password, row["salt"]), row["digest"]):
            return {"username": username, "role": row["role"], "department": row["department"]}

    def categories(self):
        return [Category(**row) for row in self.rows("SELECT * FROM categories ORDER BY name")]

    def submit(self, student, item, created=None):
        if item.kind not in TYPES or not item.subject.strip() or len(item.description.strip()) < 10:
            raise ValueError("Choose a type, enter a subject and write at least ten description characters.")
        created = created or now()
        with self.conn:
            user = self.conn.execute("SELECT department FROM users WHERE username=? AND role='student'", (student,)).fetchone()
            if not user:
                raise ValueError("A student account is required.")
            cur = self.conn.execute("""INSERT INTO complaints(student,kind,subject,description,service,
                department,status,created) VALUES(?,?,?,?,?,?,'Submitted',?)""",
                (student, item.kind, item.subject.strip(), item.description.strip(), item.service, user[0], created))
            number = cur.lastrowid
            ref = f"CMP-{created[:4]}-{number:04d}"
            self.conn.execute("UPDATE complaints SET ref=? WHERE id=?", (ref, number))
            self.record(number, StatusHistory("Submitted", created), Response(student, "Submission received."), user[0], None, None)
        return ref

    def record(self, number, event, response, department, assignee, category):
        self.conn.execute("""INSERT INTO history(complaint,time,author,status,comment,department,assignee,category)
            VALUES(?,?,?,?,?,?,?,?)""", (number, event.timestamp, response.author, event.status,
            response.comment, department, assignee, category))

    def update(self, number, author, status, comment, department, assignee, category, timestamp=None):
        if status not in STATUSES or not comment.strip() or not department.strip():
            raise ValueError("Choose a status and department and enter an action note.")
        staff = {r["username"] for r in self.rows("SELECT username FROM users WHERE role IN ('staff','admin')")}
        if author not in staff or (assignee and assignee not in staff):
            raise ValueError("A staff account is required.")
        timestamp = timestamp or now()
        with self.conn:
            self.conn.execute("""UPDATE complaints SET status=?,department=?,assignee=?,category=?,
                resolved=CASE WHEN ?='Resolved' THEN COALESCE(resolved,?) ELSE NULL END WHERE id=?""",
                (status, department, assignee, category, status, timestamp, number))
            self.record(number, StatusHistory(status, timestamp), Response(author, comment.strip()),
                        department, assignee, category)
