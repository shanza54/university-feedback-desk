"""Build a reproducible fictional dataset. Run once for a fresh database."""
import secrets
from datetime import datetime, timedelta
from pathlib import Path

from database import Database
from models import Complaint, Student, Staff, DEPARTMENTS, STATUSES, TYPES

# Labels are assigned to examples independently of the suggestion function.
EXAMPLES = [
    ("Internet", "wifi internet network router", "Wifi disconnects during lectures", "Wireless access keeps dropping"),
    ("Library", "library book books borrowing", "Library books are overdue despite return", "Borrowing desk closes early"),
    ("Transport", "bus route shuttle transport", "Morning bus misses the last stop", "Shuttle timetable needs revision"),
    ("Teaching", "lecture teaching instructor", "Lecture slides arrive after class", "Instructor feedback helped our group"),
    ("Exams", "exam grading marks", "Exam marks differ from the answer sheet", "Grading breakdown is missing"),
    ("Registration", "registration enrollment portal", "Registration portal rejects my course", "Enrollment confirmation arrived late"),
    ("Timetable", "timetable schedule clash", "Timetable clash between two lectures", "Schedule changes reach students late"),
    ("Laboratories", "lab equipment computer", "Lab equipment fails during practicals", "Computer screens flicker during class"),
    ("Facilities", "lights water facilities", "Lights flicker in the study room", "Drinking water dispenser needs repair"),
]


def seed(db):
    if db.rows("SELECT username FROM users LIMIT 1"):
        return
    with db.conn:
        db.conn.executemany("INSERT INTO categories VALUES(?,?)", [(r[0], r[1]) for r in EXAMPLES])
    for i in range(1, 11):
        db.add_user(Student(f"01-123456-{i:03d}", DEPARTMENTS[i % 5]), "student", "Student123" if i == 1 else secrets.token_urlsafe(32))
    db.add_user(Staff("staff", "Student Affairs"), "staff", secrets.token_urlsafe(32))
    db.add_user(Staff("admin", "Administration"), "admin", secrets.token_urlsafe(32))
    start = datetime.now().replace(microsecond=0) - timedelta(days=110)

    for i in range(200):
        category, _, first, second = EXAMPLES[i % len(EXAMPLES)]
        subject = first if (i // len(EXAMPLES)) % 2 == 0 else second
        description = f"{subject} in block {chr(65 + i % 5)} during week {i // 14 + 1}."
        student = f"01-123456-{1 + i % 10:03d}"
        created = start + timedelta(hours=12 * i)
        ref = db.submit(student, Complaint(TYPES[(i // 5) % 3], subject, description, category), created.isoformat())
        row = db.rows("SELECT * FROM complaints WHERE ref=?", (ref,))[0]
        status = STATUSES[i % 5]
        db.update(row["id"], "staff", status, "Reviewed and classified by the service desk.",
                  row["department"], "staff", category, (created + timedelta(days=i % 7 + 1)).isoformat())
