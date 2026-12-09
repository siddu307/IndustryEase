"""SQLite connections and schema setup for the existing Flask application."""

import sqlite3
from pathlib import Path

import click
from flask import current_app, g
from flask.cli import with_appcontext


def get_db():
    """Reuse one connection in the current Flask application context."""
    if "db" not in g:
        connection = sqlite3.connect(current_app.config["DATABASE"])
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
        except sqlite3.Error:
            connection.close()
            raise
        g.db = connection
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def initialize_database():
    Path(current_app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    with current_app.open_resource("schema.sql", mode="r", encoding="utf-8") as schema:
        sql = schema.read()
    db = get_db()
    with db:
        db.executescript("BEGIN IMMEDIATE;\n" + sql)
        columns = {row["name"] for row in db.execute("PRAGMA table_info(applications)")}
        if "resubmission_note" not in columns:
            db.execute("ALTER TABLE applications ADD COLUMN resubmission_note TEXT CHECK (length(resubmission_note) <= 1000)")


def validate_relationships(db):
    """Check role and category rules before committing writes that change relationships."""
    checks = [
        (
            """
            SELECT industry.industry_id
            FROM industries AS industry
            JOIN users AS owner ON owner.user_id = industry.entrepreneur_id
            WHERE owner.role <> 'entrepreneur'
            LIMIT 1
            """,
            "Industry {} must belong to an entrepreneur",
        ),
        (
            """
            SELECT application.application_id
            FROM applications AS application
            JOIN approvals AS category ON category.approval_id = application.approval_id
            JOIN users AS officer ON officer.user_id = application.assigned_officer_id
            WHERE officer.role <> 'department_officer'
               OR officer.department_id IS NOT category.department_id
            LIMIT 1
            """,
            "Application {} must be assigned to an officer in its approval department",
        ),
        (
            """
            SELECT document.document_id
            FROM documents AS document
            JOIN applications AS application ON application.application_id = document.application_id
            JOIN approval_required_documents AS requirement
                ON requirement.required_document_id = document.required_document_id
            WHERE requirement.approval_id <> application.approval_id
            LIMIT 1
            """,
            "Document {} must match a requirement for its application's approval category",
        ),
    ]
    for query, message in checks:
        problem = db.execute(query).fetchone()
        if problem is not None:
            raise sqlite3.IntegrityError(message.format(problem[0]))


@click.command("init-db")
@with_appcontext
def init_db_command():
    """Create missing database tables and indexes without deleting data."""
    try:
        initialize_database()
    except (OSError, sqlite3.Error) as error:
        raise click.ClickException(f"Could not initialize SQLite: {error}") from error
    click.echo("SQLite schema initialized. Existing records were preserved.")


def init_app(app):
    app.config.setdefault("DATABASE", Path(app.instance_path) / "industryease.db")
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
