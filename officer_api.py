"""Authorized review operations for assigned Department Officers."""

from datetime import date

from flask import Blueprint, g, jsonify

from auth import login_required
from database import get_db
from portal_data import (
    Problem, VERIFICATION, application_json, field, get_application, json_data, notify, scoped_applications, write,
)
from private_files import stored_file

bp = Blueprint("officer_api", __name__, url_prefix="/api/officer")
OFFICER = "department_officer"
TRANSITIONS = {"pending": {"under_review"}, "under_review": {"approved", "rejected", "additional_info_required"}}


def require_review(row):
    if row["status"] != "under_review":
        raise Problem("This application must be under review to make that change.", 409)


def current_view(db, row_id):
    return jsonify(application=application_json(db, get_application(db, g.user, row_id), files=True))


@bp.get("/data")
@login_required(OFFICER)
def data():
    db = get_db()
    applications = scoped_applications(db, g.user)
    department = db.execute("SELECT department_name FROM departments WHERE department_id = ?", (g.user["department_id"],)).fetchone()
    categories = {}
    entrepreneurs = {}
    industries = {}
    for row in applications:
        category = row["approval_id"]
        if category not in categories:
            categories[category] = {
                "name": row["approval_name"], "departmentId": row["department_id"],
                "requiredDocuments": dict(db.execute(
                    "SELECT required_document_id, document_name FROM approval_required_documents WHERE approval_id = ?",
                    (category,),
                ).fetchall()),
            }
        entrepreneurs[row["entrepreneur_id"]] = {"name": row["entrepreneur_name"], "email": row["entrepreneur_email"],
                                                   "phone": row["phone"]}
        industries[row["industry_id"]] = {"name": row["industry_name"], "type": row["industry_type"],
                                          "location": row["location"], "registrationNumber": row["registration_number"]}
    return jsonify(applications=[application_json(db, row, files=True) for row in applications], categories=categories,
                   industries=industries, entrepreneurs=entrepreneurs, departments={g.user["department_id"]: department[0]})


@bp.get("/applications/<application_id>")
@login_required(OFFICER)
def details(application_id):
    return current_view(get_db(), application_id)


@bp.patch("/applications/<application_id>/documents/<document_id>")
@login_required(OFFICER)
def verification(application_id, document_id):
    status = field(json_data(), "verification", "Verification")
    if status not in VERIFICATION:
        raise Problem("Select a valid verification status.")
    db = get_db()
    with write(db):
        require_review(get_application(db, g.user, application_id))
        result = db.execute(
            "UPDATE documents SET verification_status=? WHERE document_id=? AND application_id=?",
            (status, document_id, application_id),
        )
        if not result.rowcount:
            raise Problem("Document not found.", 404)
    return current_view(db, application_id)


@bp.patch("/applications/<application_id>/remarks")
@login_required(OFFICER)
def remarks(application_id):
    text = field(json_data(), "remarks", "Remarks", limit=1000, required=False)
    db = get_db()
    with write(db):
        require_review(get_application(db, g.user, application_id))
        db.execute("UPDATE applications SET remarks=? WHERE application_id=?", (text or None, application_id))
    return current_view(db, application_id)


def check_approval(db, row):
    documents = db.execute(
        """SELECT r.document_name, doc.file_path, doc.verification_status
           FROM approval_required_documents r
           LEFT JOIN documents doc ON doc.required_document_id = r.required_document_id AND doc.application_id = ?
           WHERE r.approval_id = ?""",
        (row["application_id"], row["approval_id"]),
    ).fetchall()
    if not documents:
        raise Problem("The approval category has no required-document checklist.", 409)
    missing = [doc["document_name"] for doc in documents if not stored_file(doc["file_path"])]
    if missing:
        raise Problem("Valid uploaded files are required for: " + ", ".join(missing) + ".", 409)
    if any(doc["verification_status"] == "invalid" for doc in documents):
        raise Problem("Resolve invalid required documents before approving.", 409)
    if any(doc["verification_status"] != "verified" for doc in documents):
        raise Problem("Verify all required documents before approving.", 409)


@bp.post("/applications/<application_id>/transition")
@login_required(OFFICER)
def transition(application_id):
    data = json_data()
    target = field(data, "status", "Status")
    remarks = field(data, "remarks", "Remarks", limit=1000, required=False)
    db = get_db()
    with write(db):
        row = get_application(db, g.user, application_id)
        if target not in TRANSITIONS.get(row["status"], ()):
            raise Problem("That operation is unavailable for the current application status.", 409)
        if target == "under_review":
            db.execute("UPDATE applications SET status=? WHERE application_id=?", (target, application_id))
        else:
            if target in {"rejected", "additional_info_required"} and not remarks:
                raise Problem("Remarks are required for this decision.")
            if target == "approved":
                check_approval(db, row)
            decision_date = date.today().isoformat() if target in {"approved", "rejected"} else None
            db.execute(
                "UPDATE applications SET status=?, remarks=?, decision_date=? WHERE application_id=?",
                (target, remarks or None, decision_date, application_id),
            )
            if target == "additional_info_required":
                notify(db, row["entrepreneur_id"], application_id, f"Additional information is required for {application_id}. See the officer remarks.")
            else:
                notify(db, row["entrepreneur_id"], application_id, f"Application {application_id} was {target}.")
    return current_view(db, application_id)
