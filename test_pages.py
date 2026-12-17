"""Exercise the real Streamlit forms on a temporary copy of the demo database."""
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from database import Database


def widget(widgets, label):
    return next(w for w in widgets if w.label == label)


class PageTests(unittest.TestCase):
    def test_student_staff_and_admin(self):
        root = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "copy.db"
            from sample_data import seed
            demo = Database(path)
            seed(demo)
            original_count = demo.rows("SELECT COUNT(*) AS total FROM complaints")[0]["total"]
            demo.conn.close()
            with patch("database.Database", side_effect=lambda: Database(path)):
                app = AppTest.from_file(str(root / "app.py"), default_timeout=45)
                staff_password = secrets.token_urlsafe(32)
                admin_password = secrets.token_urlsafe(32)
                app.secrets["staff_password"] = staff_password
                app.secrets["admin_password"] = admin_password
                app.run()

                def login(name, password):
                    app.text_input[0].set_value(name)
                    app.text_input[1].set_value(password)
                    widget(app.button, "Sign in").click().run()
                    self.assertFalse(app.exception)

                login("01-123456-001", "Student123")
                self.assertFalse(app.radio)
                widget(app.button, "Submit").click().run()
                self.assertTrue(app.error)
                widget(app.text_input, "Subject").set_value("Test router")
                widget(app.text_area, "Description").set_value("Wifi router disconnects in library")
                widget(app.button, "Submit").click().run()
                self.assertIn("CMP-", app.success[0].value)
                widget(app.button, "Sign out").click().run()
                login("staff", staff_password)
                widget(app.text_input, "Find reference, subject or student ID").set_value("Test router").run()
                widget(app.selectbox, "Current status").select("Resolved")
                widget(app.selectbox, "Responsible staff").select("staff")
                widget(app.selectbox, "Reviewed category").select("Internet")
                widget(app.text_area, "Response to student").set_value("Replaced the router.")
                widget(app.button, "Save update").click().run()
                self.assertFalse(app.exception)
                app.radio[0].set_value("Dashboard").run()
                self.assertFalse(app.exception)
                self.assertEqual(app.metric[0].value, str(original_count + 1))
                widget(app.button, "Sign out").click().run()
                login("admin", admin_password)
                app.radio[0].set_value("Administration").run()
                self.assertFalse(app.exception)
                self.assertTrue(widget(app.button, "Create account"))
                widget(app.button, "Sign out").click().run()
                login("01-123456-001", "Student123")
                widget(app.text_input, "Search my references or subjects").set_value("Test router").run()
                self.assertTrue(any("Resolved" in box.label for box in app.expander))
                self.assertIn("Replaced the router.", str(app.table[0].value))
            db = Database(path)
            record = db.rows("SELECT * FROM complaints WHERE subject='Test router' ORDER BY id DESC")[0]
            self.assertEqual((record["status"], record["category"]), ("Resolved", "Internet"))
            db.conn.close()


