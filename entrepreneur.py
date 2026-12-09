"""Owned industries, applications, drafts, resubmission and private downloads."""

import json
import re
import secrets
from datetime import date

from flask import Blueprint, flash, g, jsonify, request, send_file, url_for

from auth import login_required
from database import get_db
from portal_data import (
    STATUS, Problem, application_json, eligible_officer, field, get_application, json_data, new_id, notify,
    scoped_applications, write,
)
from private_files import inspect_upload, remove_files, stored_file, write_file

bp = Blueprint("entrepreneur", __name__)
OWNER = "entrepreneur"


def industries_for(db, user_id):
    return [dict(row) for row in db.execute(
        """SELECT industry_id AS id, industry_name AS name, industry_type AS type, location,
                  registration_number AS registration
           FROM industries WHERE entrepreneur_id = ? ORDER BY industry_name, industry_id""",
        (user_id,),
    )]


def owned_industry(db, industry_id):
    industry = db.execute(
        "SELECT * FROM industries WHERE industry_id = ? AND entrepreneur_id = ?",
        (industry_id, g.user["user_id"]),
    ).fetchone()
    if not industry:
        raise Problem("Industry not found.", 404)
    return industry


@bp.get("/api/entrepreneur/industries")
@login_required(OWNER)
def list_industries():
    return jsonify(industries=industries_for(get_db(), g.user["user_id"]))


@bp.post("/api/entrepreneur/industries")
@bp.patch("/api/entrepreneur/industries/<industry_id>")
@login_required(OWNER)
def manage_industries(industry_id=None):
    db = get_db()
    data = json_data()
    name = field(data, "name", "Industry name", limit=150)
    kind = field(data, "type", "Industry type", limit=80)
    location = field(data, "location", "Location", limit=200)
    registration = field(data, "registration", "Registration number", limit=80)
    with write(db):
        if industry_id:
            owned_industry(db, industry_id)
        if db.execute(
            """SELECT 1 FROM industries WHERE entrepreneur_id=? AND registration_number=? COLLATE NOCASE
               AND industry_id <> ?""", (g.user["user_id"], registration, industry_id or "")
        ).fetchone():
            raise Problem("You already have an industry with that registration number.", 409)
        if industry_id:
            db.execute(
                "UPDATE industries SET industry_name=?, industry_type=?, location=?, registration_number=? WHERE industry_id=?",
                (name, kind, location, registration, industry_id),
            )
        else:
            industry_id = new_id("IND")
            db.execute(
                """INSERT INTO industries (industry_id, entrepreneur_id, industry_name, industry_type, location, registration_number)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (industry_id, g.user["user_id"], name, kind, location, registration),
            )
    return jsonify(id=industry_id), (201 if request.method == "POST" else 200)


def read_draft(db):
    row = db.execute("SELECT payload FROM application_drafts WHERE entrepreneur_id = ?", (g.user["user_id"],)).fetchone()
    return json.loads(row["payload"]) if row else {}


@bp.route("/api/entrepreneur/draft", methods=["GET", "PUT"])
@login_required(OWNER)
def draft():
    db = get_db()
    if request.method == "GET":
        return jsonify(draft=read_draft(db))
    data = json_data()
    values = {key: field(data, key, label, limit=limit, required=False)
              for key, label, limit in (
                  ("industryId", "Industry", 80), ("approvalId", "Approval category", 80),
                  ("projectDescription", "Project description", 2000),
              )}
    with write(db):
        if values["industryId"]:
            owned_industry(db, values["industryId"])
        if values["approvalId"] and not db.execute("SELECT 1 FROM approvals WHERE approval_id=?", (values["approvalId"],)).fetchone():
            raise Problem("Select a valid approval category.")
        db.execute(
            """INSERT INTO application_drafts (entrepreneur_id, payload) VALUES (?, ?)
               ON CONFLICT (entrepreneur_id) DO UPDATE SET payload=excluded.payload""",
            (g.user["user_id"], json.dumps(values)),
        )
    return jsonify(draft=values)


def required_files(db, approval_id):
    return [dict(row) for row in db.execute(
        """SELECT required_document_id AS id, document_name AS name
           FROM approval_required_documents WHERE approval_id=? ORDER BY document_name""", (approval_id,)
    )]


def validate_files(requirements, existing=None):
    existing = existing or {}
    if not requirements:
        raise Problem("This approval category has no document checklist.", 409)
    valid_fields = {"document_" + entry["id"] for entry in requirements}
    if set(request.files) - valid_fields:
        raise Problem("A submitted file does not match the required checklist.")
    uploads = {}
    for entry in requirements:
        key = entry["id"]
        documents = [upload for upload in request.files.getlist("document_" + key) if upload.filename]
        if len(documents) > 1:
            raise Problem("Upload one file per checklist item.")
        if documents:
            uploads[key] = inspect_upload(documents[0])
        else:
            previous = existing.get(key)
            if not previous or previous["verification_status"] == "invalid" or not stored_file(previous["file_path"]):
                raise Problem("Upload a valid file for " + entry["name"] + ".")
    return uploads


def save_documents(db, application_id, uploads, created, existing=None):
    stale = []
    existing = existing or {}
    for requirement_id, upload in uploads.items():
        name, kind, reference = write_file(upload, created)
        previous = existing.get(requirement_id)
        if previous:
            old = stored_file(previous["file_path"])
            if old:
                stale.append(old)
            db.execute(
                """UPDATE documents SET document_name=?, document_type=?, file_path=?, verification_status='not_verified'
                   WHERE document_id=?""", (name, kind, reference, previous["document_id"])
            )
        else:
            db.execute(
                """INSERT INTO documents (document_id, application_id, required_document_id, document_name, document_type, file_path)
                   VALUES (?, ?, ?, ?, ?, ?)""", (new_id("DOC"), application_id, requirement_id, name, kind, reference)
            )
    return stale


def confirmation(application_id, created):
    if created:
        flash("Application submitted. You can track its status here.")
    return jsonify(id=application_id, redirect=url_for("dashboard", view="applications", application=application_id)), (201 if created else 200)


@bp.post("/api/entrepreneur/applications")
@login_required(OWNER)
def submit_application():
    db, created_files = get_db(), []
    token = field(request.form, "submissionToken", "Submission token", limit=32)
    if not re.fullmatch(r"[0-9a-f]{32}", token):
        raise Problem("Refresh the form before submitting.")
    application_id = "APP-" + token
    try:
        with write(db):
            previous = db.execute("SELECT entrepreneur_id FROM applications WHERE application_id=?", (application_id,)).fetchone()
            if previous:
                if previous["entrepreneur_id"] != g.user["user_id"]:
                    raise Problem("Refresh the form before submitting.", 409)
                return confirmation(application_id, False)
            industry = owned_industry(db, field(request.form, "industryId", "Industry"))
            if not all(industry[key] for key in ("industry_type", "location", "registration_number")):
                raise Problem("Complete the industry type, location and registration number in My Industry before applying.")
            approval_id = field(request.form, "approvalId", "Approval category")
            category = db.execute("SELECT department_id FROM approvals WHERE approval_id=?", (approval_id,)).fetchone()
            if not category:
                raise Problem("Select a valid approval category.")
            submitted_department = request.form.get("departmentId")
            if submitted_department and submitted_department != category["department_id"]:
                raise Problem("The selected department does not match the approval category.")
            description = field(request.form, "projectDescription", "Project description", limit=2000)
            if request.form.get("declaration") != "accepted":
                raise Problem("Accept the declaration before submitting.")
            uploads = validate_files(required_files(db, approval_id))
            officer_id = eligible_officer(db, category["department_id"])
            db.execute(
                """INSERT INTO applications (application_id, entrepreneur_id, industry_id, approval_id, assigned_officer_id,
                       submission_date, project_description, declaration_accepted) VALUES (?, ?, ?, ?, ?, ?, ?, 1)""",
                (application_id, g.user["user_id"], industry["industry_id"], approval_id, officer_id,
                 date.today().isoformat(), description),
            )
            save_documents(db, application_id, uploads, created_files)
            db.execute("DELETE FROM application_drafts WHERE entrepreneur_id=?", (g.user["user_id"],))
            notify(db, officer_id, application_id, f"New application {application_id} was assigned to you.")
            notify(db, g.user["user_id"], application_id, f"Application {application_id} was submitted.")
    except Exception:
        remove_files(created_files)
        raise
    return confirmation(application_id, True)


@bp.post("/api/entrepreneur/applications/<application_id>/resubmit")
@login_required(OWNER)
def resubmit(application_id):
    db, created_files = get_db(), []
    try:
        with write(db):
            row = get_application(db, g.user, application_id)
            if row["status"] != "additional_info_required":
                raise Problem("Only applications awaiting additional information can be resubmitted.", 409)
            note = field(request.form, "responseNote", "Corrections", limit=1000)
            existing = {doc["required_document_id"]: doc for doc in db.execute(
                """SELECT document_id, required_document_id, verification_status, file_path FROM documents
                   WHERE application_id=?""", (application_id,)
            )}
            uploads = validate_files(required_files(db, row["approval_id"]), existing)
            stale = save_documents(db, application_id, uploads, created_files, existing)
            db.execute("UPDATE applications SET status='under_review', resubmission_note=? WHERE application_id=?", (note, application_id))
            notify(db, row["assigned_officer_id"], application_id, f"The entrepreneur resubmitted additional information for {application_id}.")
    except Exception:
        remove_files(created_files)
        raise
    remove_files(stale)
    flash("Corrections submitted. Your application is under review.")
    return jsonify(id=application_id, redirect=url_for("dashboard", view="applications", application=application_id))


@bp.get("/documents/<document_id>")
@login_required("entrepreneur", "department_officer")
def download(document_id):
    db = get_db()
    document = db.execute("SELECT application_id, document_name, file_path FROM documents WHERE document_id=?", (document_id,)).fetchone()
    if not document:
        raise Problem("Document not found.", 404)
    get_application(db, g.user, document["application_id"])
    path = stored_file(document["file_path"])
    if not path:
        raise Problem("No file is attached to this document record.", 404)
    try:
        response = send_file(path, download_name=document["document_name"], as_attachment=True,
                             mimetype="application/octet-stream", conditional=False)
    except OSError as error:
        raise Problem("The file is unavailable.", 404) from error
    response.headers["Cache-Control"] = "no-store"
    return response


def application_form_context():
    db = get_db()
    target = request.args.get("resubmit")
    industries = industries_for(db, g.user["user_id"])
    if target:
        row = get_application(db, g.user, target)
        if row["status"] != "additional_info_required":
            raise Problem("This application is not awaiting additional information.", 409)
        required = required_files(db, row["approval_id"])
        documents = {doc["required_document_id"]: doc for doc in db.execute(
            "SELECT required_document_id, verification_status, file_path FROM documents WHERE application_id=?", (target,)
        )}
        for item in required:
            doc = documents.get(item["id"])
            item["replaceRequired"] = not doc or doc["verification_status"] == "invalid" or not stored_file(doc["file_path"])
        return dict(resubmission=dict(row), form_data={"requirements": required}, industries=industries)
    categories = [dict(row) for row in db.execute(
        """SELECT p.approval_id AS id, p.approval_name AS name, p.department_id AS departmentId,
                  d.department_name AS department FROM approvals p JOIN departments d USING(department_id)
           ORDER BY p.approval_name"""
    )]
    for category in categories:
        category["requirements"] = required_files(db, category["id"])
    return dict(resubmission=None, industries=industries, categories=categories,
                form_data={"industries": industries, "categories": categories, "draft": read_draft(db)},
                submission_token=secrets.token_hex(16))



def dashboard_context():
    db = get_db()
    user = g.user

    industries = industries_for(db, user["user_id"])

    rows = scoped_applications(db, user)
    records = []

    for row in rows:
        record = application_json(db, row, files=True)
        record.update(
            approval=row["approval_name"],
            industry=row["industry_name"],
            department=row["department_name"]
        )
        records.append(record)

    # Get compliance requirements belonging only to this entrepreneur
    compliance_rows = db.execute(
        """
        SELECT c.*, i.industry_name
        FROM compliance c
        JOIN industries i USING(industry_id)
        WHERE i.entrepreneur_id = ?
        ORDER BY c.due_date
        """,
        (user["user_id"],)
    ).fetchall()

    # Calculate compliance status using the due date
    today = date.today()
    compliance = []

    for row in compliance_rows:
        item = dict(row)
        due_date = date.fromisoformat(str(item["due_date"])[:10])
        days_remaining = (due_date - today).days

        item["days_remaining"] = days_remaining

        if days_remaining < 0:
            item["due_status"] = "Overdue"
        elif days_remaining <= 7:
            item["due_status"] = "Due Soon"
        else:
            item["due_status"] = "Upcoming"

        compliance.append(item)

    # Compliance summary counts
    compliance_stats = {
        "total": len(compliance),
        "overdue": sum(
            item["due_status"] == "Overdue"
            for item in compliance
        ),
        "due_soon": sum(
            item["due_status"] == "Due Soon"
            for item in compliance
        ),
        "upcoming": sum(
            item["due_status"] == "Upcoming"
            for item in compliance
        )
    }

    # Get government schemes
    schemes = db.execute(
        "SELECT * FROM government_schemes ORDER BY scheme_name"
    ).fetchall()

    # Application filters
    view = request.args.get("view", "")
    query = request.args.get("q", "").strip().casefold()
    status = request.args.get("status", "")

    matches = [
        record for record in records
        if (not status or status == record["statusCode"])
        and any(
            query in record[key].casefold()
            for key in ("id", "industry", "approval")
        )
    ]

    # Existing application statistics
    stats = (
        len(records),
        sum(r["statusCode"] == "under_review" for r in records),
        sum(r["statusCode"] == "approved" for r in records),
        sum(r["statusCode"] == "additional_info_required" for r in records)
    )

    # Send all dashboard information to the template
    return dict(
        view=view,
        stats=stats,
        industries=industries,
        recent=records[:5],
        applications=matches,
        compliance=compliance,
        compliance_stats=compliance_stats,
        schemes=schemes,
        statuses=STATUS,
        selected_status=status,
        selected_id=request.args.get("application")
    )