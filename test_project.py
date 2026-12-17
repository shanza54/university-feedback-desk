"""Run with python -m unittest -v test_project."""
import csv
import tempfile
import unittest
from datetime import date
from pathlib import Path

from analysis import TextAnalyzer
from database import Database
from models import Complaint, Staff, Student, Category
from reports import ReportGenerator


class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "test.db"
        self.db = Database(self.path)
        self.student = "01-123456-001"
        self.db.add_user(Student(self.student, "Computing"), "student", "Student123")
        self.db.add_user(Staff("staff", "Engineering"), "staff", "TemporaryTestPassword")
        self.item = Complaint("Complaint", "Slow wifi", "Library wifi disconnects frequently")

    def tearDown(self):
        self.db.conn.close()
        self.folder.cleanup()

    def test_validation(self):
        for subject, description in [("", "Library wifi is slow"), ("Wifi", " ")]:
            with self.assertRaises(ValueError):
                self.db.submit(self.student, Complaint("Complaint", subject, description))
        with self.assertRaises(ValueError):
            self.db.add_user(Student("abc", "Computing"), "student", "Student123")
        self.assertIsNone(self.db.login("staff", "incorrect"))

    def test_lifecycle(self):
        ref = self.db.submit(self.student, self.item, "2026-09-30T12:00:00")
        with self.assertRaises(ValueError):
            self.db.update(1, self.student, "Resolved", "Done", "Engineering", None, None)
        self.db.update(1, "staff", "Resolved", "Router replaced", "Engineering",
                       "staff", None, "2026-10-02T12:00:00")
        self.db.conn.close()
        self.db = Database(self.path)
        rows = self.db.rows("SELECT * FROM complaints WHERE ref=?", (ref,))
        self.assertEqual(rows[0]["assignee"], "staff")
        self.assertEqual(len(self.db.rows("SELECT * FROM history")), 2)
        report = ReportGenerator(rows)
        received, closed = report.period(date(2026,10,1), date(2026,10,31), "Engineering")
        self.assertEqual((len(received), len(closed)), (0, 1))
        self.assertEqual(report.metrics(received, closed)["Avg. days to resolve"], 2)

    def test_text(self):
        a = TextAnalyzer()
        categories = [Category("Internet", "network wifi")]
        self.assertEqual(a.suggest("The WIFI!", categories), ("Internet", ["wifi"]))
        self.assertEqual(a.suggest("unknown", categories), ("", []))
        self.assertAlmostEqual(a.similarity("slow wifi", "broken wifi"), 1/3)
        self.assertEqual(a.similarity("", ""), 0)


if __name__ == "__main__":
    unittest.main()
