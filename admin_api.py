"""Administrator data and management endpoints. Applications remain read-only except assignment."""

import sqlite3

from flask import Blueprint, g, jsonify, request

from auth import ROLE_LABELS, login_required, valid_email
from database import get_db, validate_relationships
from portal_data import Problem, application_json, field, get_application, iso_date, json_data, new_id, notify, scoped_applications, write

bp = Blueprint("admin_api", __name__, url_prefix="/api/admin")
ADMIN = "administrator"
TABLES = {
    "departments": ("departments", "department_id", "DEP", {"name": "department_name", "description": "description"}),
    "categories": ("approvals", "approval_id", "APR", {"name": "approval_name", "departmentId": "department_id", "description": "description"}),
    "requirements": ("compliance", "compliance_id", "CMP", {"industryId": "industry_id", "requirement": "requirement", "dueDate": "due_date", "description": "description"}),
    "schemes": ("government_schemes", "scheme_id", "SCH", {"name": "scheme_name", "description": "description", "eligibility": "eligibility", "benefits": "benefits"}),
}


def rows(db, query):
    return [dict(row) for row in db.execute(query)]


@bp.get("/data")
@login_required(ADMIN)
def data():
    db = get_db()
    users = rows(db, """SELECT user_id AS id, name, email, phone, role, account_status AS status,
                       department_id AS departmentId FROM users ORDER BY name, user_id""")
    for user in users:
        user["role"] = ROLE_LABELS[user["role"]]
        user["status"] = user["status"].title()
    categories = rows(db, """SELECT approval_id AS id, approval_name AS name, description, department_id AS departmentId
                             FROM approvals ORDER BY approval_name""")
    for category in categories:
        category["documents"] = ", ".join(row[0] for row in db.execute(
            "SELECT document_name FROM approval_required_documents WHERE approval_id = ? ORDER BY document_name",
            (category["id"],),
        ))
    applications = [application_json(db, row) for row in scoped_applications(db, g.user)]
    departments = rows(db, "SELECT department_id AS id, department_name AS name, description FROM departments ORDER BY name")
    return jsonify(
        users=users, departments=departments, categories=categories, applications=applications,
        industries=rows(db, "SELECT industry_id AS id, industry_name AS name, entrepreneur_id AS ownerId FROM industries ORDER BY name"),
        requirements=rows(db, """SELECT compliance_id AS id, industry_id AS industryId, requirement, due_date AS dueDate, description
                                FROM compliance ORDER BY due_date, compliance_id"""),
        schemes=rows(db, "SELECT scheme_id AS id, scheme_name AS name, description, eligibility, benefits FROM government_schemes ORDER BY name"),
        stats={"users": len(users), "departments": len(departments), "applications": len(applications),
               "pending": sum(record["statusCode"] == "pending" for record in applications)},
    )


def check_relationships(db):
    try:
        validate_relationships(db)
    except sqlite3.IntegrityError as error:
        raise Problem("This change would invalidate an industry owner or an existing application assignment.", 409) from error


def update_user(db, user_id, payload):
    account = db.execute("SELECT role, account_status FROM users WHERE user_id = ?", (user_id,)).fetchone()
    if account is None:
        raise Problem("User not found.", 404)

    label_roles = {label: role for role, label in ROLE_LABELS.items()}
    role = field(payload, "role", "Role") if "role" in payload else account["role"]
    role = label_roles.get(role, role)
    status = field(payload, "status", "Status").lower() if "status" in payload else account["account_status"]
    if role not in ROLE_LABELS or status not in {"active", "inactive"}:
        raise Problem("Select a valid role and account status.")
    if user_id == g.user["user_id"] and (role != ADMIN or status != "active"):
        raise Problem("You must keep your Administrator role and active account.", 409)

    if set(payload) == {"status"}:
        db.execute("UPDATE users SET account_status = ? WHERE user_id = ?", (status, user_id))
        return

    name = field(payload, "name", "Full name", limit=120)
    email = field(payload, "email", "Email address", limit=254).lower()
    phone = field(payload, "phone", "Phone", limit=24, required=False)
    if not valid_email(email):
        raise Problem("Enter a valid email address.")
    if db.execute("SELECT 1 FROM users WHERE email = ? AND user_id <> ?", (email, user_id)).fetchone():
        raise Problem("This email address is already registered.", 409)
    department = field(payload, "departmentId", "Department", required=role == "department_officer") if role == "department_officer" else None
    if department and not db.execute("SELECT 1 FROM departments WHERE department_id = ?", (department,)).fetchone():
        raise Problem("Select a valid department.")
    db.execute("UPDATE users SET name=?, email=?, phone=?, role=?, account_status=?, department_id=? WHERE user_id=?",
               (name, email, phone or None, role, status, department, user_id))
    check_relationships(db)


def update_record(db, kind, record_id, payload):
    table, id_column, prefix, fields = TABLES[kind]
    old = db.execute(f"SELECT * FROM {table} WHERE {id_column} = ?", (record_id,)).fetchone() if record_id else None
    if record_id and old is None:
        raise Problem("Record not found.", 404)
    values = {column: field(payload, key, labels.get(key, key.capitalize()), limit=2000 if key != "name" else 150)
              for key, column in fields.items()}
    record_id = record_id or new_id(prefix)
    checklist = None

    if kind == "requirements":
        values["due_date"] = iso_date(values["due_date"])
        if not db.execute("SELECT 1 FROM industries WHERE industry_id = ?", (values["industry_id"],)).fetchone():
            raise Problem("Select a valid industry.")
    if kind == "categories":
        department = values["department_id"]
        if not db.execute("SELECT 1 FROM departments WHERE department_id = ?", (department,)).fetchone():
            raise Problem("Select a valid department.")
        items = [item.strip() for item in field(payload, "documents", "Required documents", limit=2500)
                 .replace("\n", ",").split(",") if item.strip()]
        if not items or len(items) > 12 or any(len(item) > 150 for item in items) or len({item.casefold() for item in items}) != len(items):
            raise Problem("Enter one to twelve distinct checklist items (up to 150 characters each).")
        current = [row[0] for row in db.execute(
            "SELECT document_name FROM approval_required_documents WHERE approval_id = ?", (record_id,)
        )]
        checklist = items if set(current) != set(items) else None
        in_use = old and db.execute("SELECT 1 FROM applications WHERE approval_id = ? LIMIT 1", (record_id,)).fetchone()
        if in_use and (department != old["department_id"] or checklist is not None):
            raise Problem("The department and document checklist are locked while applications use this category.", 409)

    if "name" in fields:
        column = fields["name"]
        query = f"SELECT 1 FROM {table} WHERE {column} = ? AND {id_column} <> ?"
        args = [values[column], record_id]
        if kind == "categories":
            query += " AND department_id = ?"
            args.append(values["department_id"])
        if db.execute(query, args).fetchone():
            raise Problem("A record with that name already exists.", 409)

    if old:
        assignments = ", ".join(f"{column} = ?" for column in values)
        db.execute(f"UPDATE {table} SET {assignments} WHERE {id_column} = ?", (*values.values(), record_id))
    else:
        columns = ", ".join(values)
        placeholders = ", ".join("?" for _ in values)
        db.execute(f"INSERT INTO {table} ({id_column}, {columns}) VALUES (?, {placeholders})", (record_id, *values.values()))
    if checklist is not None:
        db.execute("DELETE FROM approval_required_documents WHERE approval_id = ?", (record_id,))
        db.executemany(
            "INSERT INTO approval_required_documents (required_document_id, approval_id, document_name) VALUES (?, ?, ?)",
            [(new_id("REQ"), record_id, item) for item in checklist],
        )
    return record_id


labels = {"industryId": "Industry", "departmentId": "Department", "dueDate": "Due date"}


@bp.post("/records/<kind>")
@bp.route("/records/<kind>/<record_id>", methods=["PATCH", "DELETE"])
@login_required(ADMIN)
def manage(kind, record_id=None):
    db = get_db()
    with write(db):
        if request.method == "DELETE":
            if kind != "schemes":
                raise Problem("This record cannot be removed.", 405)
            if not db.execute("DELETE FROM government_schemes WHERE scheme_id = ?", (record_id,)).rowcount:
                raise Problem("Scheme not found.", 404)
        elif kind == "users" and record_id:
            update_user(db, record_id, json_data())
        elif kind in TABLES:
            record_id = update_record(db, kind, record_id, json_data())
        else:
            raise Problem("Management operation not found.", 404)
    return jsonify(id=record_id), (201 if request.method == "POST" else 200)


@bp.patch("/applications/<application_id>/assignment")
@login_required(ADMIN)
def assign(application_id):
    db = get_db()
    officer_id = field(json_data(), "officerId", "Officer")
    with write(db):
        application = get_application(db, g.user, application_id)
        if application["status"] != "pending":
            raise Problem("Only pending applications can be assigned or reassigned.", 409)
        officer = db.execute(
            """SELECT 1 FROM users WHERE user_id = ? AND department_id = ?
               AND role = 'department_officer' AND account_status = 'active'""",
            (officer_id, application["department_id"]),
        ).fetchone()
        if not officer:
            raise Problem("Select an active officer from the responsible department.")
        if officer_id != application["assigned_officer_id"]:
            db.execute("UPDATE applications SET assigned_officer_id = ? WHERE application_id = ?", (officer_id, application_id))
            notify(db, officer_id, application_id, f"Application {application_id} was assigned to you.")
            notify(db, application["entrepreneur_id"], application_id, f"An officer was assigned to {application_id}.")
    return jsonify(id=application_id)
