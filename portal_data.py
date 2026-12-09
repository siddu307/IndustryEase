"""Shared validation and application queries for the three portal roles."""

import sqlite3
from contextlib import contextmanager
from datetime import date
from uuid import uuid4

from flask import jsonify, render_template, request

STATUS = {"pending": "Pending", "under_review": "Under Review", "approved": "Approved",
          "rejected": "Rejected", "additional_info_required": "Additional Info Required"}
VERIFICATION = {"not_verified": "Not Verified", "verified": "Verified", "invalid": "Invalid"}
FINAL = {"approved", "rejected"}


class Problem(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def problem_response(error):
    if request.path.startswith("/api/"):
        return jsonify(error=str(error)), error.status
    return render_template("error.html", title="Request unavailable", message=str(error)), error.status


def json_data():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise Problem("Send a JSON object.")
    return data


def field(data, key, label, *, limit=500, required=True):
    value = data.get(key, "")
    if not isinstance(value, str):
        raise Problem(f"{label} must be text.")
    value = value.strip()
    if required and not value:
        raise Problem(f"{label} is required.")
    if len(value) > limit or "\0" in value:
        raise Problem(f"{label} must be no more than {limit} characters and contain no null characters.")
    return value


def iso_date(value):
    try:
        if date.fromisoformat(value).isoformat() == value:
            return value
    except ValueError:
        pass
    raise Problem("Enter a valid date.")


def new_id(prefix):
    return f"{prefix}-{uuid4().hex[:20]}"


@contextmanager
def write(db):
    """Serialize related writes and inspect current state inside the lock."""
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            yield
    except sqlite3.IntegrityError as error:
        raise Problem("The change conflicts with an existing record or relationship.", 409) from error


def application_rows(db, condition="", args=()):
    # condition comes only from the role-specific queries in this module and route handlers.
    return db.execute(
        """
        SELECT a.*, u.name AS entrepreneur_name, u.email AS entrepreneur_email, u.phone,
               i.industry_name, i.industry_type, i.location, i.registration_number,
               p.approval_name, p.department_id, d.department_name, o.name AS officer_name
        FROM applications a
        JOIN users u ON u.user_id = a.entrepreneur_id
        JOIN industries i ON i.industry_id = a.industry_id
        JOIN approvals p ON p.approval_id = a.approval_id
        JOIN departments d ON d.department_id = p.department_id
        LEFT JOIN users o ON o.user_id = a.assigned_officer_id
        """ + condition + " ORDER BY a.submission_date DESC, a.application_id DESC",
        args,
    ).fetchall()


def scoped_applications(db, user, application_id=None):
    clauses = []
    args = []
    if user["role"] == "entrepreneur":
        clauses.append("a.entrepreneur_id = ?")
        args.append(user["user_id"])
    elif user["role"] == "department_officer":
        clauses.append(
            """a.assigned_officer_id = ? AND EXISTS (
                SELECT 1 FROM users assigned WHERE assigned.user_id = a.assigned_officer_id
                AND assigned.department_id = p.department_id AND assigned.role = 'department_officer'
                AND assigned.account_status = 'active'
            )"""
        )
        args.append(user["user_id"])
    elif user["role"] != "administrator":
        raise Problem("Access denied.", 403)
    if application_id is not None:
        clauses.append("a.application_id = ?")
        args.append(application_id)
    return application_rows(db, "WHERE " + " AND ".join(clauses) if clauses else "", args)


def get_application(db, user, application_id):
    rows = scoped_applications(db, user, application_id)
    if not rows:
        raise Problem("Application not found.", 404)
    return rows[0]


def document_metadata(db, application_id):
    return db.execute(
        """SELECT document_id, required_document_id, document_name, document_type, file_path, verification_status
           FROM documents WHERE application_id = ? ORDER BY document_name""",
        (application_id,),
    ).fetchall()


def application_json(db, row, *, files=False):
    result = {
        "id": row["application_id"], "entrepreneurId": row["entrepreneur_id"], "industryId": row["industry_id"],
        "categoryId": row["approval_id"], "departmentId": row["department_id"], "officerId": row["assigned_officer_id"],
        "officerName": row["officer_name"], "submitted": row["submission_date"], "status": STATUS[row["status"]],
        "statusCode": row["status"], "remarks": row["remarks"], "decided": row["decision_date"],
        "description": row["project_description"],
        "responseNote": row["resubmission_note"] if "resubmission_note" in row.keys() else None,
    }
    result["documents"] = [
        {"id": doc["document_id"], "requirementId": doc["required_document_id"], "name": doc["document_name"],
         "type": doc["document_type"], "verification": VERIFICATION[doc["verification_status"]],
         "hasFile": bool(doc["file_path"]), **({"download": "/documents/" + doc["document_id"]} if files and doc["file_path"] else {})}
        for doc in document_metadata(db, row["application_id"])
    ]
    return result


def notify(db, user_id, application_id, message):
    if user_id:
        db.execute(
            "INSERT INTO notifications (notification_id, user_id, application_id, message) VALUES (?, ?, ?, ?)",
            (new_id("NOT"), user_id, application_id, message),
        )


def eligible_officer(db, department_id):
    """Pick the first active officer by ID from the category's department."""
    row = db.execute(
        """SELECT user_id FROM users WHERE role = 'department_officer' AND account_status = 'active'
           AND department_id = ? ORDER BY user_id LIMIT 1""", (department_id,)
    ).fetchone()
    return row["user_id"] if row else None
