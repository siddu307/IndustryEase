"""Sign-in, registration and authorization for the shared portal."""

import re
import secrets
import sqlite3
from functools import wraps

from flask import Blueprint, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db

bp = Blueprint("auth", __name__)
ROLE_LABELS = {"entrepreneur": "Entrepreneur", "department_officer": "Department Officer", "administrator": "Administrator"}
HOME = {"entrepreneur": "dashboard", "department_officer": "officer_dashboard", "administrator": "admin_dashboard"}


def valid_email(email):
    return len(email) <= 254 and re.fullmatch(r"[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+", email) is not None


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


def is_api():
    return request.path.startswith("/api/")


def login_required(*roles):
    def decorate(view):
        @wraps(view)
        def protected(*args, **kwargs):
            if g.user is None:
                if is_api():
                    return jsonify(error="Sign in to continue."), 401
                return redirect(url_for("auth.login"))
            if roles and g.user["role"] not in roles:
                message = "Your account does not have access to this page."
                if is_api():
                    return jsonify(error=message), 403
                return render_template("error.html", title="Access denied", message=message), 403
            return view(*args, **kwargs)
        return protected
    return decorate


@bp.before_app_request
def load_user_and_check_csrf():
    g.user = None
    if request.endpoint == "static":
        return

    user_id = session.get("user_id")
    if user_id:
        g.user = get_db().execute(
            """SELECT user_id, name, email, role, department_id FROM users
               WHERE user_id = ? AND account_status = 'active'""",
            (user_id,),
        ).fetchone()
        if g.user is None:
            session.clear()

    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        if is_api() and g.user is None:
            return jsonify(error="Sign in to continue."), 401
        expected = session.get("_csrf")
        submitted = request.headers.get("X-CSRF-Token") or request.form.get("_csrf", "")
        if not expected or not submitted.isascii() or not secrets.compare_digest(expected, submitted):
            message = "The form token is missing or expired. Refresh the page and try again."
            if is_api():
                return jsonify(error=message), 400
            return render_template("error.html", title="Form expired", message=message), 400


@bp.app_context_processor
def template_auth():
    return {"csrf_token": csrf_token, "role_labels": ROLE_LABELS, "role_home": HOME}


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for(HOME[g.user["role"]]))
    email = ""
    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT user_id, role, account_status, password_hash FROM users WHERE email = ?", (email,)
        ).fetchone() if valid_email(email) and 0 < len(password) <= 128 else None
        if user and user["account_status"] == "active" and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["user_id"]
            session.permanent = True
            return redirect(url_for(HOME[user["role"]]), code=303)
        error = "Sign-in failed. Check your email and password, or contact your administrator."
    return render_template("login.html", email=email, error=error), (401 if error else 200)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for(HOME[g.user["role"]]))
    values = {}
    error = None
    if request.method == "POST":
        values = {key: request.form.get(key, "").strip() for key in ("name", "email", "phone")}
        values["email"] = values["email"].lower()
        password = request.form.get("password", "")
        if not 1 <= len(values["name"]) <= 120 or not valid_email(values["email"]):
            error = "Enter your full name and a valid email address."
        elif not re.fullmatch(r"[+0-9(). -]{7,24}", values["phone"]) or len(re.findall(r"[0-9]", values["phone"])) < 7:
            error = "Enter a valid phone number."
        elif not 12 <= len(password) <= 128:
            error = "Choose a password between 12 and 128 characters."
        elif password != request.form.get("confirmation", ""):
            error = "The passwords do not match."
        else:
            db = get_db()
            try:
                with db:
                    db.execute(
                        """INSERT INTO users (user_id, name, email, phone, password_hash, role)
                           VALUES (?, ?, ?, ?, ?, 'entrepreneur')""",
                        ("USR-" + secrets.token_hex(8), values["name"], values["email"], values["phone"],
                         generate_password_hash(password)),
                    )
            except sqlite3.IntegrityError:
                error = "This email address is already registered."
            else:
                return redirect(url_for("auth.login", registered=1), code=303)
    return render_template("register.html", values=values, error=error), (400 if error else 200)


@bp.post("/logout")
@login_required()
def logout():
    session.clear()
    return redirect(url_for("auth.login"), code=303)
