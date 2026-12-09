import importlib
import secrets
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from werkzeug.security import check_password_hash

import app as app_module
from database import get_db, validate_relationships


DEMO_COUNTS = {
    "departments": 3,
    "users": 7,
    "industries": 4,
    "approvals": 3,
    "approval_required_documents": 6,
    "applications": 10,
    "application_drafts": 0,
    "documents": 6,
    "compliance": 3,
    "government_schemes": 2,
    "notifications": 0,
}


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "database" / "test.sqlite3"
        self.app = app_module.app
        config = patch.dict(self.app.config, {"DATABASE": self.path})
        config.start()
        self.addCleanup(config.stop)
        self.cli = self.app.test_cli_runner()
        self.password = secrets.token_hex(16)

    def run_command(self, name, *, password=None):
        prompt_input = f"{password}\n{password}\n" if password else None
        result = self.cli.invoke(args=[name], input=prompt_input)
        self.assertEqual(result.exit_code, 0, result.output)
        if password:
            self.assertNotIn(password, result.output)
        return result.output

    def load_demo(self):
        self.run_command("init-db")
        return self.run_command("seed-db", password=self.password)

    def table_counts(self, db):
        return {table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in DEMO_COUNTS}

    def test_connection_enforcement_and_teardown(self):
        self.run_command("init-db")
        with self.app.app_context():
            connection = get_db()
            self.assertIs(connection, get_db())
            self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            self.assertIsInstance(connection.execute("SELECT 1").fetchone(), sqlite3.Row)
            actual_tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            self.assertEqual(actual_tables, set(DEMO_COUNTS))
        with self.assertRaises(sqlite3.ProgrammingError):
            connection.execute("SELECT 1")
        with self.app.app_context():
            self.assertEqual(get_db().execute("PRAGMA foreign_keys").fetchone()[0], 1)

    def test_seed_preserves_records_and_hashes_on_repeat(self):
        self.assertIn(f"Inserted {sum(DEMO_COUNTS.values())} demo records", self.load_demo())
        with self.app.app_context():
            db = get_db()
            self.assertEqual(self.table_counts(db), DEMO_COUNTS)
            hashes = [row[0] for row in db.execute("SELECT password_hash FROM users ORDER BY user_id")]
            self.assertEqual(len(set(hashes)), 7)
            self.assertTrue(all(value != self.password and check_password_hash(value, self.password) for value in hashes))
            with db:
                db.execute("UPDATE departments SET description = ? WHERE department_id = ?", ("Team edit", "DEP001"))

        self.run_command("init-db")
        self.assertIn("Inserted 0 demo records", self.run_command("seed-db"))
        with self.app.app_context():
            db = get_db()
            self.assertEqual(self.table_counts(db), DEMO_COUNTS)
            self.assertEqual(db.execute("SELECT description FROM departments WHERE department_id = 'DEP001'").fetchone()[0],
                             "Team edit")
            self.assertEqual([row[0] for row in db.execute("SELECT password_hash FROM users ORDER BY user_id")], hashes)

    def test_seed_conflict_rolls_back_the_whole_transaction(self):
        self.run_command("init-db")
        with self.app.app_context():
            db = get_db()
            with db:
                db.execute(
                    "INSERT INTO government_schemes VALUES (?, ?, ?, ?, ?)",
                    ("TEAM001", "Clean Manufacturing Grant", "Existing description", "Existing rules", "Existing benefits"),
                )
        result = self.cli.invoke(args=["seed-db"], input=f"{self.password}\n{self.password}\n")
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("UNIQUE constraint failed", result.output)
        with self.app.app_context():
            self.assertEqual(self.table_counts(get_db()), dict.fromkeys(DEMO_COUNTS, 0) | {"government_schemes": 1})

    def test_seed_rejects_passwords_that_login_cannot_accept(self):
        self.run_command("init-db")
        too_long = self.password * 5
        result = self.cli.invoke(args=["seed-db"], input=f"{too_long}\n{too_long}\n")
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("between 12 and 128", result.output)
        self.assertNotIn(too_long, result.output)
        with self.app.app_context():
            self.assertEqual(self.table_counts(get_db()), dict.fromkeys(DEMO_COUNTS, 0))

    def test_seed_before_init_does_not_create_a_file(self):
        result = self.cli.invoke(args=["seed-db"])
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("Run init-db", result.output)
        self.assertFalse(self.path.exists())

    def test_sqlite_rejects_invalid_or_duplicate_data(self):
        self.load_demo()
        statements = [
            ("UPDATE users SET email = ? WHERE user_id = 'USR002'", "ANANYA.RAO@EXAMPLE.COM"),
            ("UPDATE users SET department_id = ? WHERE user_id = 'USR005'", "MISSING"),
            ("UPDATE users SET department_id = ? WHERE user_id = 'USR005'", None),
            ("UPDATE applications SET approval_id = ? WHERE application_id = 'APP101'", "MISSING"),
            ("UPDATE applications SET industry_id = ? WHERE application_id = 'APP101'", "IND002"),
            ("UPDATE applications SET status = ? WHERE application_id = 'APP101'", "unknown"),
            ("UPDATE documents SET application_id = ? WHERE document_id = 'DOC001'", "MISSING"),
            ("UPDATE documents SET verification_status = ? WHERE document_id = 'DOC001'", "unknown"),
            ("UPDATE compliance SET due_date = ? WHERE compliance_id = 'CMP001'", "2027-02-30"),
            ("INSERT INTO notifications (notification_id, user_id, message) VALUES ('NOT001', ?, 'Test')", "MISSING"),
        ]
        with self.app.app_context():
            db = get_db()
            for query, value in statements:
                with self.subTest(query=query, value=value):
                    with self.assertRaises(sqlite3.IntegrityError), db:
                        db.execute(query, (value,))
            with self.assertRaises(sqlite3.IntegrityError), db:
                db.execute("DELETE FROM applications WHERE application_id = 'APP101'")
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_cross_table_validator_rejects_mismatches(self):
        self.load_demo()
        cases = [
            (
                "INSERT INTO industries (industry_id, entrepreneur_id, industry_name) VALUES ('IND999', 'USR007', 'Test')",
                "must belong to an entrepreneur",
            ),
            ("UPDATE applications SET assigned_officer_id = 'USR006' WHERE application_id = 'APP101'", "approval department"),
            ("UPDATE applications SET assigned_officer_id = 'USR007' WHERE application_id = 'APP101'", "approval department"),
            ("UPDATE documents SET required_document_id = 'REQ003' WHERE document_id = 'DOC001'", "approval category"),
        ]
        with self.app.app_context():
            db = get_db()
            for query, reason in cases:
                with self.subTest(query=query):
                    with self.assertRaisesRegex(sqlite3.IntegrityError, reason), db:
                        db.execute(query)
                        validate_relationships(db)
            validate_relationships(db)

    def test_reconciled_applications_and_dashboard_counts(self):
        self.load_demo()
        with self.app.app_context():
            db = get_db()
            validate_relationships(db)
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            required = db.execute(
                "SELECT document_name FROM approval_required_documents WHERE approval_id = ? ORDER BY required_document_id",
                ("APR001",),
            )
            self.assertEqual([row[0] for row in required], ["Registration certificate", "Site layout"])
            self.assertEqual(db.execute("SELECT count(*) FROM documents WHERE file_path IS NOT NULL").fetchone()[0], 0)
            rows = db.execute(
                "SELECT application_id, status FROM applications WHERE assigned_officer_id = ? ORDER BY application_id",
                ("USR005",),
            )
            self.assertEqual([tuple(row) for row in rows],
                             [("APP101", "pending"), ("APP104", "rejected"), ("APP106", "under_review"), ("APP107", "approved")])
            officer = db.execute(
                """
                SELECT count(*), sum(status = 'pending'), sum(status = 'under_review'),
                       sum(status IN ('approved', 'rejected')), sum(status = 'additional_info_required')
                FROM applications WHERE assigned_officer_id = ?
                """,
                ("USR005",),
            ).fetchone()
            self.assertEqual(tuple(officer), (4, 1, 1, 2, 0))
            admin = db.execute(
                """
                SELECT (SELECT count(*) FROM users), (SELECT count(*) FROM departments),
                       count(*), sum(status = 'pending') FROM applications
                """
            ).fetchone()
            self.assertEqual(tuple(admin), (7, 3, 10, 3))
            legacy = db.execute("SELECT application_id FROM applications WHERE application_id LIKE 'APP00%' ORDER BY application_id")
            self.assertEqual([row[0] for row in legacy], ["APP001", "APP002", "APP003"])

    def test_fresh_flask_start_and_anonymous_routes_do_not_touch_database(self):
        self.load_demo()
        original_bytes = self.path.read_bytes()
        try:
            with patch("sqlite3.connect", side_effect=AssertionError("Routes must not open the database")):
                restarted = importlib.reload(app_module).app
                restarted.config["DATABASE"] = self.path
                with restarted.test_client() as client:
                    for route in ("/", "/application", "/admin", "/officer"):
                        self.assertEqual(client.get(route).status_code, 302, route)
        finally:
            app_module.app = self.app
        self.assertEqual(self.path.read_bytes(), original_bytes)

    def test_phase_6a_schema_upgrade_preserves_existing_rows(self):
        from database import initialize_database
        from seed import seed_database

        legacy = Path(app_module.app.root_path, "schema.sql").read_text(encoding="utf-8")
        legacy = "\n".join(line for line in legacy.splitlines() if "resubmission_note TEXT" not in line)
        with self.app.app_context():
            self.path.parent.mkdir(parents=True)
            db = get_db()
            db.executescript(legacy)
            seed_database(db, self.password)
            with db:
                db.execute("UPDATE departments SET description='A team edit' WHERE department_id='DEP001'")
            self.assertNotIn("resubmission_note", {row[1] for row in db.execute("PRAGMA table_info(applications)")})
            initialize_database()
            initialize_database()
            self.assertIn("resubmission_note", {row[1] for row in db.execute("PRAGMA table_info(applications)")})
            self.assertEqual(self.table_counts(db), DEMO_COUNTS)
            self.assertEqual(db.execute("SELECT description FROM departments WHERE department_id='DEP001'").fetchone()[0],"A team edit")
