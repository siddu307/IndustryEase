import secrets
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from werkzeug.security import check_password_hash

from app import app
from database import get_db, initialize_database
from seed import seed_database


class PortalTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        config = patch.dict(app.config, TESTING=True, DATABASE=self.root / "test.db", UPLOAD_DIR=self.root / "files")
        config.start()
        self.addCleanup(config.stop)
        self.password = secrets.token_hex(16)
        with app.app_context():
            initialize_database()
            seed_database(get_db(), self.password)
        self.client = app.test_client()

    def token(self, client=None, page="/login"):
        client = client or self.client
        client.get(page)
        with client.session_transaction() as session:
            return session["_csrf"]

    def signin(self, email, client=None, password=None):
        client = client or self.client
        return client.post("/login", data={"email": email, "password": password or self.password, "_csrf": self.token(client)})

    def headers(self, client=None, page="/"):
        client = client or self.client
        return {"X-CSRF-Token": self.token(client, page)}

    def test_role_redirect_and_protected_routes(self):
        roles = [
            ("ananya.rao@example.com", "/", "/officer", "Ananya Rao"),
            ("priya.nair@example.com", "/officer", "/admin", "Priya Nair"),
            ("neha.iyer@example.com", "/admin", "/application", "Neha Iyer"),
        ]
        for route in ("/", "/admin", "/officer", "/application"):
            self.assertEqual(self.client.get(route).location, "/login")
        for email, home, forbidden, name in roles:
            client = app.test_client()
            with client.session_transaction() as session:
                session["previous"] = "value"
            response = self.signin(email, client)
            self.assertEqual(response.status_code, 303)
            self.assertEqual(response.location, home)
            with client.session_transaction() as session:
                self.assertNotIn("previous", session)
                self.assertNotIn("_csrf", session)
            self.assertEqual(client.get("/login").location, home)
            self.assertIn(name, client.get(home).get_data(as_text=True))
            self.assertEqual(client.get(forbidden).status_code, 403)
            self.assertEqual(client.get("/logout").status_code, 405)
            self.assertEqual(client.post("/logout").status_code, 400)
            self.assertEqual(client.post("/logout", headers=self.headers(client, home)).status_code, 303)
            self.assertEqual(client.get(home).location, "/login")

    def test_bad_credentials_and_session_deactivation(self):
        self.assertEqual(self.client.post("/login").status_code, 400)
        for email in ("unknown@example.com", "vikram.das@example.com"):
            self.assertEqual(self.signin(email).status_code, 401)
        self.assertEqual(self.signin("ananya.rao@example.com", password="incorrect").status_code, 401)
        self.assertEqual(self.signin("ananya.rao@example.com").status_code, 303)
        with app.app_context():
            db = get_db()
            with db:
                db.execute("UPDATE users SET account_status = 'inactive' WHERE user_id = ?", ("USR001",))
        self.assertEqual(self.client.get("/").location, "/login")
        with self.client.session_transaction() as session:
            self.assertNotIn("user_id", session)

    def test_registration_uses_unique_entrepreneur_identity_and_hashes_password(self):
        data = {"name": "Local Entrepreneur", "phone": "+91 90000 00000", "email": "New@example.com",
                "password": self.password, "confirmation": "different", "role": "administrator",
                "_csrf": self.token(page="/register")}
        self.assertEqual(self.client.post("/register", data=data).status_code, 400)
        data["confirmation"] = self.password
        self.assertEqual(self.client.post("/register", data=data).status_code, 303)
        data["email"] = "NEW@example.com"
        self.assertEqual(self.client.post("/register", data=data).status_code, 400)
        with app.app_context():
            row = get_db().execute("SELECT role, password_hash FROM users WHERE email = ?", ("new@example.com",)).fetchone()
            self.assertEqual(row["role"], "entrepreneur")
            self.assertNotEqual(row["password_hash"], self.password)
            self.assertTrue(check_password_hash(row["password_hash"], self.password))
        self.assertEqual(self.signin("new@example.com").location, "/")


    def test_admin_management_and_assignment_rules(self):
        admin = self.client
        self.assertEqual(admin.get("/api/admin/data").status_code, 401)
        self.signin("neha.iyer@example.com")
        self.assertEqual(admin.patch("/api/admin/records/users/USR001", json={"status":"Inactive"}).status_code, 400)
        headers = self.headers(page="/admin")
        data = admin.get("/api/admin/data").get_json()
        self.assertEqual(data["stats"], {"users":7, "departments":3, "applications":10, "pending":3})
        self.assertNotIn("password", str(data["users"]).lower())
        def send(path, payload, method="POST"):
            return admin.open("/api/admin/" + path, method=method, json=payload, headers=headers)

        department = {"name":"Testing <Lab>", "description":"Shared team department"}
        result = send("records/departments", department)
        self.assertEqual(result.status_code, 201, result.get_data(as_text=True))
        dep = result.json["id"]
        self.assertEqual(send("records/departments", department).status_code, 409)
        category = {"name":"New Category", "description":"Submitted to shared storage", "departmentId":dep, "documents":"Checklist A, Checklist B"}
        result = send("records/categories", category)
        self.assertEqual(result.status_code, 201)
        approval = result.json["id"]
        self.assertEqual(send("records/categories/" + approval, {**category, "documents":"New Checklist"}, "PATCH").status_code, 200)
        self.assertEqual(send("records/categories/APR001", {**category, "departmentId":"DEP001"}, "PATCH").status_code, 409)
        self.assertEqual(send("records/requirements", {"industryId":"IND001", "requirement":"Update report", "dueDate":"2027-02-31", "description":"Test"}).status_code, 400)
        self.assertEqual(send("records/requirements", {"industryId":"IND001", "requirement":"Update report", "dueDate":"2027-02-28", "description":"Test"}).status_code, 201)
        scheme = send("records/schemes", {"name":"Team grant", "description":"Test", "eligibility":"Local industry", "benefits":"Training"})
        self.assertEqual(scheme.status_code, 201)
        self.assertEqual(send("records/schemes/" + scheme.json["id"], None, "DELETE").status_code, 200)
        self.assertEqual(send("records/departments/" + dep, {"name":"Renamed", "description":"Persistent"}, "PATCH").status_code, 200)
        result = admin.get("/api/admin/data").json
        self.assertEqual(next(item for item in result["departments"] if item["id"] == dep)["name"], "Renamed")
        self.assertEqual(result["stats"]["departments"], 4)
        self.assertEqual(send("records/users/USR007", {"status":"Inactive"}, "PATCH").status_code, 409)
        self.assertEqual(send("records/users/USR001", {"name":"Ananya Rao","email":"ananya.rao@example.com","role":"Administrator"}, "PATCH").status_code, 409)
        self.assertEqual(send("records/users/USR006", {"name":"Arjun Patel","email":"arjun.patel@example.com","role":"Department Officer","departmentId":dep}, "PATCH").status_code, 409)
        self.assertEqual(send("applications/APP101/assignment", {"officerId":"USR006"}, "PATCH").status_code, 400)
        self.assertEqual(send("applications/APP104/assignment", {"officerId":"USR005"}, "PATCH").status_code, 409)
        self.assertEqual(send("applications/APP001/assignment", {"officerId":"USR005"}, "PATCH").status_code, 409)
        owner = app.test_client()
        self.signin("ananya.rao@example.com", owner)
        self.assertEqual(owner.get("/api/admin/data").status_code, 403)
        self.assertEqual(owner.post("/api/admin/records/departments", json=department, headers=self.headers(owner)).status_code, 403)


    def test_officer_review_persistence_and_guards(self):
        self.signin("priya.nair@example.com")
        path = "/api/officer/applications/"
        headers = self.headers(page="/officer")
        data = self.client.get("/api/officer/data").json
        self.assertEqual({row["id"] for row in data["applications"]}, {"APP101","APP104","APP106","APP107"})
        self.assertEqual(self.client.get(path + "APP102").status_code, 404)
        def transition(identifier, status, remarks=""):
            return self.client.post(path + identifier + "/transition", json={"status":status,"remarks":remarks}, headers=headers)

        self.assertEqual(transition("APP101", "approved").status_code, 409)
        self.assertEqual(transition("APP101", "under_review").status_code, 200)
        self.assertEqual(transition("APP101", "under_review").status_code, 409)
        note = "Read <sample> paperwork"
        self.assertEqual(self.client.patch(path + "APP101/remarks", json={"remarks":note}, headers=headers).status_code, 200)
        self.assertEqual(self.client.patch(path + "APP101/remarks", json={"remarks":"x" * 1001}, headers=headers).status_code, 400)
        self.assertEqual(self.client.get(path + "APP101").json["application"]["remarks"], note)
        self.assertEqual(self.client.patch(path + "APP101/documents/DOC003", json={"verification":"verified"}, headers=headers).status_code, 404)
        for doc in ("DOC001", "DOC002"):
            self.assertEqual(self.client.patch(path + "APP101/documents/" + doc, json={"verification":"verified"}, headers=headers).status_code, 200)
        self.assertIn("uploaded files", transition("APP101", "approved").json["error"])
        self.assertEqual(transition("APP101", "rejected").status_code, 400)
        self.assertEqual(transition("APP101", "additional_info_required").status_code, 400)
        self.assertEqual(transition("APP101", "additional_info_required", "Replace site layout").status_code, 200)
        self.assertEqual(transition("APP101", "under_review").status_code, 409)
        self.assertEqual(self.client.patch(path + "APP101/documents/DOC001", json={"verification":"invalid"}, headers=headers).status_code, 409)
        self.assertEqual(transition("APP106", "rejected", "Incorrect layout").status_code, 200)
        self.assertEqual(transition("APP106", "approved").status_code, 409)
        with app.app_context():
            records = get_db().execute("SELECT status, remarks, decision_date FROM applications WHERE application_id = 'APP106'").fetchone()
            self.assertEqual(tuple(records)[:2], ("rejected", "Incorrect layout"))
            self.assertTrue(records["decision_date"])
        admin = app.test_client()
        self.signin("neha.iyer@example.com", admin)
        self.assertEqual(admin.post(path + "APP101/transition", json={"status":"approved"}, headers=self.headers(admin, "/admin")).status_code, 403)
        officer = app.test_client()
        self.signin("arjun.patel@example.com", officer)
        self.assertEqual(officer.post(path + "APP101/transition", json={"status":"under_review"}, headers=self.headers(officer, "/officer")).status_code, 404)


    def entrepreneur_workflow(self):
        owner, officer, admin = self.client, app.test_client(), app.test_client()
        self.assertEqual(self.signin("ananya.rao@example.com", owner).status_code, 303)
        self.assertEqual(self.signin("priya.nair@example.com", officer).status_code, 303)
        self.assertEqual(self.signin("neha.iyer@example.com", admin).status_code, 303)
        return owner, officer, admin, self.headers(owner, "/application"), self.headers(officer, "/officer"), self.headers(admin, "/admin")

    def new_industry(self, owner, headers):
        result = owner.post("/api/entrepreneur/industries", headers=headers, json={
            "name":"Workflow Industry <Test>", "type":"Manufacturing", "location":"Coimbatore", "registration":"LOCAL-2026"
        })
        self.assertEqual(result.status_code, 201, result.get_data(as_text=True))
        return result.json["id"]

    def supporting_file(self, name="document.png", content=None):
        from base64 import b64decode
        from io import BytesIO
        if content is None:
            content = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aSt0AAAAASUVORK5CYII=")
        return BytesIO(content), name

    def submit_payload(self, industry, token=None, category="APR001"):
        return {
            "industryId":industry, "approvalId":category, "projectDescription":"A prototype manufacturing project.",
            "declaration":"accepted", "submissionToken":token or secrets.token_hex(16),
            "document_REQ001":self.supporting_file("../registration.png"), "document_REQ002":self.supporting_file("layout.png"),
        }

    def test_entrepreneur_end_to_end_approve_reject_and_resubmit(self):
        owner, officer, admin, oh, rh, ah = self.entrepreneur_workflow()
        industry = self.new_industry(owner, oh)
        self.assertEqual(owner.patch("/api/entrepreneur/industries/" + industry, headers=oh, json={
            "name":"Workflow Industry <Test>", "type":"Manufacturing", "location":"Pune", "registration":"LOCAL-2026"
        }).status_code, 200)
        self.assertEqual(owner.put("/api/entrepreneur/draft", headers=oh, json={
            "industryId":industry, "approvalId":"APR001", "projectDescription":"Owner-only draft"
        }).status_code, 200)
        self.assertIn("Owner-only draft", owner.get("/application").get_data(as_text=True))
        origin = "/api/entrepreneur/applications"
        token = secrets.token_hex(16)
        result = owner.post(origin, headers=oh, data=self.submit_payload(industry, token))
        self.assertEqual(result.status_code, 201, result.get_data(as_text=True))
        approved_id = result.json["id"]
        self.assertEqual(owner.post(origin, headers=oh, data=self.submit_payload(industry, token)).status_code, 200)
        self.assertEqual(owner.get("/api/entrepreneur/draft").json["draft"], {})
        self.assertIn("Workflow Industry &lt;Test&gt;", owner.get(result.json["redirect"]).get_data(as_text=True))
        self.assertEqual(len(list((self.root / "files").iterdir())), 2)
        base = "/api/officer/applications/"

        def transition(identifier, status, remarks=""):
            return officer.post(base + identifier + "/transition", headers=rh, json={"status":status,"remarks":remarks})

        def record(identifier):
            return officer.get(base + identifier).json["application"]

        def verify(identifier, doc, state="verified"):
            return officer.patch(base + identifier + "/documents/" + doc, headers=rh, json={"verification":state})

        sent = record(approved_id)
        self.assertEqual((sent["status"], sent["officerId"]), ("Pending", "USR005"))
        self.assertEqual(next(row for row in admin.get("/api/admin/data").json["applications"] if row["id"] == approved_id)["status"],"Pending")
        docs = sent["documents"]
        for doc in docs:
            response = officer.get(doc["download"])
            self.assertEqual(response.status_code, 200)
            self.assertIn("attachment;", response.headers["Content-Disposition"])
            response.close()
            response = owner.get(doc["download"])
            self.assertEqual(response.status_code, 200)
            response.close()
            self.assertEqual(admin.get(doc["download"]).status_code, 403)
        self.assertEqual(transition(approved_id,"under_review").status_code,200)
        self.assertEqual(transition(approved_id,"approved").status_code,409)
        self.assertEqual(verify(approved_id,docs[0]["id"],"invalid").status_code,200)
        self.assertEqual(transition(approved_id,"approved").status_code,409)
        for doc in docs:
            self.assertEqual(verify(approved_id,doc["id"]).status_code,200)
        self.assertEqual(transition(approved_id,"approved","Reviewed required documents.").status_code,200)
        self.assertEqual(transition(approved_id,"rejected","Undo").status_code,409)
        self.assertIn("Approved", owner.get("/?view=applications&application=" + approved_id).get_data(as_text=True))
        self.assertEqual(next(row for row in admin.get("/api/admin/data").json["applications"] if row["id"] == approved_id)["status"],"Approved")

        result = owner.post(origin, headers=oh, data=self.submit_payload(industry))
        rejected_id = result.json["id"]
        self.assertEqual(transition(rejected_id,"under_review").status_code,200)
        self.assertEqual(transition(rejected_id,"rejected").status_code,400)
        self.assertEqual(transition(rejected_id,"rejected","Layout is not compliant.").status_code,200)
        self.assertIn("Layout is not compliant.",owner.get("/?view=applications&status=rejected").get_data(as_text=True))

        result = owner.post(origin, headers=oh, data=self.submit_payload(industry))
        resubmitted_id = result.json["id"]
        self.assertEqual(transition(resubmitted_id,"under_review").status_code,200)
        self.assertEqual(transition(resubmitted_id,"additional_info_required","Replace the layout.").status_code,200)
        self.assertEqual(transition(resubmitted_id,"approved").status_code,409)
        self.assertIn("Replace the layout.",owner.get("/application?resubmit=" + resubmitted_id).get_data(as_text=True))
        self.assertEqual(owner.post(origin + "/" + resubmitted_id + "/resubmit", headers=oh, data={
            "responseNote":"Updated site layout", "document_REQ002":self.supporting_file("replacement.png")
        }).json["id"],resubmitted_id)
        review = record(resubmitted_id)
        self.assertEqual((review["status"], review["remarks"], review["responseNote"]),
                         ("Under Review","Replace the layout.","Updated site layout"))
        self.assertTrue(all(doc["verification"] == "Not Verified" for doc in review["documents"]))
        for doc in review["documents"]:
            self.assertEqual(verify(resubmitted_id,doc["id"]).status_code,200)
        self.assertEqual(transition(resubmitted_id,"approved").status_code,200)

        with app.app_context():
            db = get_db()
            self.assertEqual(db.execute("SELECT count(*) FROM applications").fetchone()[0], 13)
            self.assertTrue(db.execute("SELECT 1 FROM notifications WHERE user_id='USR005' AND message LIKE '%resubmitted%'").fetchone())
            self.assertFalse(db.execute("SELECT 1 FROM documents WHERE file_path LIKE '%/%' OR file_path LIKE '%..%'").fetchone())
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

        stranger = app.test_client()
        self.signin("kabir.sen@example.com", stranger)
        self.assertNotIn(approved_id, stranger.get("/?view=applications").get_data(as_text=True))
        self.assertEqual(stranger.get(docs[0]["download"]).status_code,404)
        self.assertEqual(stranger.get("/application?resubmit=" + resubmitted_id).status_code,404)
        self.assertEqual(stranger.get("/api/entrepreneur/draft").json["draft"], {})
        self.assertEqual(owner.get("/?view=compliance").status_code,200)
        self.assertIn("Clean Manufacturing Grant",owner.get("/?view=schemes").get_data(as_text=True))

    def test_upload_validation_scope_and_unassigned_submission(self):
        owner, officer, admin, oh, rh, ah = self.entrepreneur_workflow()
        industry = self.new_industry(owner, oh)
        origin = "/api/entrepreneur/applications"
        self.assertEqual(owner.post(origin, data=self.submit_payload(industry)).status_code,400)
        self.assertEqual(owner.post(origin, headers=oh, data=self.submit_payload("IND002")).status_code,404)
        data = self.submit_payload(industry)
        data.pop("document_REQ001")
        self.assertEqual(owner.post(origin, headers=oh, data=data).status_code,400)
        data = self.submit_payload(industry)
        data["document_REQ001"] = self.supporting_file("looks-like.png", b"Not a PNG")
        self.assertEqual(owner.post(origin, headers=oh, data=data).status_code,400)
        with patch.dict(app.config, MAX_DOCUMENT_BYTES=16):
            self.assertEqual(owner.post(origin, headers=oh, data=self.submit_payload(industry)).status_code,413)
        with patch.dict(app.config, MAX_CONTENT_LENGTH=256):
            self.assertEqual(owner.post(origin, headers=oh, data=self.submit_payload(industry)).status_code,413)
        self.assertFalse((self.root / "files").exists())
        data = self.submit_payload(industry, category="APR003")
        data["document_REQ005"] = data.pop("document_REQ001")
        data["document_REQ006"] = data.pop("document_REQ002")
        response = owner.post(origin, headers=oh, data=data)
        self.assertEqual(response.status_code,201,response.get_data(as_text=True))
        identifier = response.json["id"]
        self.assertEqual(officer.get("/api/officer/applications/" + identifier).status_code,404)
        admin_row = next(row for row in admin.get("/api/admin/data").json["applications"] if row["id"] == identifier)
        self.assertIsNone(admin_row["officerId"])
        self.assertIn("Unassigned",owner.get(response.json["redirect"]).get_data(as_text=True))


    def test_private_upload_storage_excludes_public_paths(self):
        from private_files import stored_file, upload_root
        from portal_data import Problem

        static = self.root / "site-static"
        outside = self.root / "outside.png"
        outside.write_bytes(b"fictional fixture")
        self.addCleanup(setattr, app, "static_folder", app.static_folder)
        app.static_folder = str(static)
        with app.app_context():
            self.assertIsNone(stored_file("../outside.png"))
            self.assertIsNone(stored_file(str(outside)))
            for path in (static, static / "uploads"):
                with patch.dict(app.config, UPLOAD_DIR=path):
                    with self.assertRaisesRegex(Problem, "outside the public static"):
                        upload_root()
            self.assertFalse(static.exists())

    def test_notifications_are_recipient_only_and_admin_changes_are_shared(self):
        owner, officer, admin, oh, rh, ah = self.entrepreneur_workflow()
        with app.app_context():
            db = get_db()
            with db:
                db.execute("UPDATE applications SET assigned_officer_id=NULL WHERE application_id='APP101'")
        path = "/api/admin/applications/APP101/assignment"
        self.assertEqual(admin.patch(path, headers=ah, json={"officerId":"USR005"}).status_code,200)
        self.assertEqual(admin.patch(path, headers=ah, json={"officerId":"USR005"}).status_code,200)
        items = officer.get("/api/notifications").json
        self.assertEqual(items["unread"],1)
        note = items["notifications"][0]
        self.assertEqual(note["application_id"],"APP101")
        endpoint = "/api/notifications/" + note["notification_id"] + "/read"
        self.assertEqual(owner.post(endpoint, headers=oh).status_code,404)
        self.assertEqual(officer.post(endpoint).status_code,400)
        self.assertEqual(officer.post(endpoint, headers=rh).status_code,200)
        self.assertEqual(officer.get("/api/notifications").json["unread"],0)
        self.assertNotIn(note["notification_id"], str(owner.get("/api/notifications").json))
        self.assertIn("Notifications", owner.get("/notifications").get_data(as_text=True))
        self.assertEqual(app.test_client().get("/api/notifications").status_code,401)
        self.assertEqual(admin.post("/api/admin/records/schemes", headers=ah, json={
            "name":"O'Brien's training; benefit", "description":"Supports <training>", "eligibility":"Local businesses", "benefits":"Fees"
        }).status_code,201)
        self.assertIn("Supports &lt;training&gt;", owner.get("/?view=schemes").get_data(as_text=True))
        self.assertEqual(admin.post("/api/admin/records/requirements", headers=ah, json={
            "industryId":"IND001", "requirement":"Shared requirement", "dueDate":"2027-01-01", "description":"Check a document"
        }).status_code,201)
        self.assertIn("Shared requirement", owner.get("/?view=compliance").get_data(as_text=True))
        other = app.test_client()
        self.signin("kabir.sen@example.com", other)
        self.assertNotIn("Shared requirement", other.get("/?view=compliance").get_data(as_text=True))
