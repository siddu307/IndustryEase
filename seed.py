"""Load the reconciled fictional IndustryEase records into an initialized database."""

import sqlite3
from pathlib import Path

import click
from flask import current_app
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

from database import get_db, validate_relationships


DEPARTMENTS = [
    ("DEP001", "Department of Industries", "Registers industrial units and reviews factory license applications."),
    ("DEP002", "Pollution Control Board", "Reviews environmental clearance and monitors emissions compliance."),
    ("DEP003", "Urban Development Department", "Reviews site development and industrial building plans."),
]

USERS = [
    ("USR001", "Ananya Rao", "ananya.rao@example.com", "entrepreneur", "active", None),
    ("USR002", "Kabir Sen", "kabir.sen@example.com", "entrepreneur", "active", None),
    ("USR003", "Meera Kulkarni", "meera.kulkarni@example.com", "entrepreneur", "active", None),
    ("USR004", "Vikram Das", "vikram.das@example.com", "entrepreneur", "inactive", None),
    ("USR005", "Priya Nair", "priya.nair@example.com", "department_officer", "active", "DEP001"),
    ("USR006", "Arjun Patel", "arjun.patel@example.com", "department_officer", "active", "DEP002"),
    ("USR007", "Neha Iyer", "neha.iyer@example.com", "administrator", "active", None),
]

INDUSTRIES = [
    ("IND001", "USR001", "BluePeak Textiles", "Manufacturing", "Coimbatore, Tamil Nadu"),
    ("IND002", "USR002", "GreenArc Components", None, None),
    ("IND003", "USR003", "Cedarline Packaging", None, None),
    ("IND004", "USR004", "Ironbrook Tools", "Manufacturing", "Pune, Maharashtra"),
]

APPROVALS = [
    ("APR001", "DEP001", "Factory License", "License for operating an industrial facility."),
    ("APR002", "DEP002", "Environmental Clearance", "Review of a project's environmental impact."),
    ("APR003", "DEP003", "Building Plan Approval", "Review of plans for an industrial building."),
]

REQUIREMENTS = [
    ("REQ001", "APR001", "Registration certificate"),
    ("REQ002", "APR001", "Site layout"),
    ("REQ003", "APR002", "Project report"),
    ("REQ004", "APR002", "Environmental impact assessment"),
    ("REQ005", "APR003", "Site ownership proof"),
    ("REQ006", "APR003", "Building plans"),
]

APPLICATIONS = [
    # Member 1's dashboard omits ownership and assignments. Use a single fictional industry for its three examples.
    ("APP001", "USR001", "IND001", "APR001", None, "2026-12-05", "under_review", None, None),
    ("APP002", "USR001", "IND001", "APR002", None, "2026-12-02", "approved", None, None),
    ("APP003", "USR001", "IND001", "APR003", None, "2026-11-28", "pending", None, None),
    ("APP101", "USR001", "IND001", "APR001", "USR005", "2026-12-07", "pending", None, None),
    ("APP102", "USR002", "IND002", "APR002", "USR006", "2026-12-05", "under_review", None, None),
    ("APP103", "USR003", "IND003", "APR003", None, "2026-12-02", "approved", None, None),
    ("APP104", "USR004", "IND004", "APR001", "USR005", "2026-11-30", "rejected", None, None),
    ("APP105", "USR002", "IND002", "APR003", None, "2026-11-26", "pending", None, None),
    ("APP106", "USR004", "IND004", "APR001", "USR005", "2026-12-03", "under_review", None, None),
    (
        "APP107", "USR001", "IND001", "APR001", "USR005", "2026-11-20", "approved",
        "The registration certificate and site layout met the requirements for this sample review.", "2026-11-25",
    ),
]

# The verification labels are simulated. These six rows all have file_path = NULL.
DOCUMENTS = [
    ("DOC001", "APP101", "REQ001", "not_verified"),
    ("DOC002", "APP101", "REQ002", "not_verified"),
    ("DOC003", "APP106", "REQ001", "verified"),
    ("DOC004", "APP106", "REQ002", "not_verified"),
    ("DOC005", "APP107", "REQ001", "verified"),
    ("DOC006", "APP107", "REQ002", "verified"),
]

COMPLIANCE = [
    ("CMP001", "IND001", "Factory license renewal", "2027-01-15", "Provide the current safety inspection report."),
    ("CMP002", "IND002", "Emissions monitoring", "2027-01-31", "File the quarterly monitoring report."),
    ("CMP003", "IND003", "Building plan compliance", "2027-02-12", "Provide the signed site inspection checklist."),
]

SCHEMES = [
    (
        "SCH001", "Clean Manufacturing Grant", "Supports upgrades that reduce industrial energy use.",
        "Registered small manufacturing units", "Partial reimbursement for eligible equipment",
    ),
    (
        "SCH002", "Industrial Skills Programme", "Supports workforce training for new industrial units.",
        "Newly registered industrial units", "Subsidised training and safety certification",
    ),
]


def missing_demo_users(db):
    existing_ids = {row["user_id"] for row in db.execute("SELECT user_id FROM users")}
    return [user for user in USERS if user[0] not in existing_ids]


def insert_rows(db, table, fields, rows):
    # Table and column names are checked-in constants. All record values are bound parameters.
    columns = ", ".join(fields)
    placeholders = ", ".join("?" for _ in fields)
    db.executemany(
        f"INSERT INTO {table} ({columns}) VALUES ({placeholders}) ON CONFLICT ({fields[0]}) DO NOTHING",
        rows,
    )


def seed_database(db, password=None):
    """Add missing demo IDs without updating existing rows. Roll back on any conflict."""
    initial_changes = db.total_changes
    with db:
        db.execute("BEGIN IMMEDIATE")
        users = missing_demo_users(db)
        if users and (not password or not 12 <= len(password) <= 128):
            raise ValueError("Use a local demonstration password between 12 and 128 characters for new demo accounts.")

        insert_rows(db, "departments", ("department_id", "department_name", "description"), DEPARTMENTS)
        insert_rows(
            db, "users", ("user_id", "name", "email", "role", "account_status", "department_id", "password_hash"),
            ((*user, generate_password_hash(password)) for user in users),
        )
        insert_rows(
            db, "industries", ("industry_id", "entrepreneur_id", "industry_name", "industry_type", "location"), INDUSTRIES,
        )
        insert_rows(db, "approvals", ("approval_id", "department_id", "approval_name", "description"), APPROVALS)
        insert_rows(db, "approval_required_documents", ("required_document_id", "approval_id", "document_name"), REQUIREMENTS)
        insert_rows(
            db, "applications",
            ("application_id", "entrepreneur_id", "industry_id", "approval_id", "assigned_officer_id",
             "submission_date", "status", "remarks", "decision_date"),
            APPLICATIONS,
        )
        document_names = {document_id: name for document_id, _, name in REQUIREMENTS}
        insert_rows(
            db, "documents",
            ("document_id", "application_id", "required_document_id", "document_name", "document_type", "verification_status"),
            ((doc_id, application_id, requirement_id, document_names[requirement_id], "PDF", status)
             for doc_id, application_id, requirement_id, status in DOCUMENTS),
        )
        insert_rows(db, "compliance", ("compliance_id", "industry_id", "requirement", "due_date", "description"), COMPLIANCE)
        insert_rows(db, "government_schemes", ("scheme_id", "scheme_name", "description", "eligibility", "benefits"), SCHEMES)
        validate_relationships(db)

    return db.total_changes - initial_changes


@click.command("seed-db")
@with_appcontext
def seed_db_command():
    """Add missing demonstration records without replacing existing data."""
    if not Path(current_app.config["DATABASE"]).is_file():
        raise click.ClickException("Run init-db before seeding the demonstration records.")

    try:
        db = get_db()
        if db.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'users'").fetchone() is None:
            raise click.ClickException("Run init-db before seeding the demonstration records.")
        password = None
        if missing_demo_users(db):
            password = click.prompt(
                "Choose a local-only demo password (12 to 128 characters)",
                hide_input=True,
                confirmation_prompt=True,
            )
        inserted = seed_database(db, password)
    except (sqlite3.Error, ValueError) as error:
        raise click.ClickException(f"Demo seed aborted: {error}") from error

    click.echo(f"Inserted {inserted} demo records. Existing records and passwords were preserved.")
