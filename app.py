
import secrets
from datetime import date, timedelta

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

from admin_api import bp as admin_api_bp
from auth import bp as auth_bp, login_required
from database import init_app
from entrepreneur import application_form_context, bp as entrepreneur_bp, dashboard_context
from notifications import bp as notifications_bp
from officer_api import bp as officer_api_bp
from seed import seed_db_command
from portal_data import Problem, problem_response

app = Flask(__name__)
app.config.update(
    SECRET_KEY=secrets.token_hex(32),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    MAX_CONTENT_LENGTH=20 * 1024 * 1024,
)
app.config.from_prefixed_env(prefix="INDUSTRYEASE")
init_app(app)
app.cli.add_command(seed_db_command)
app.register_blueprint(auth_bp)
app.register_blueprint(admin_api_bp)
app.register_blueprint(officer_api_bp)
app.register_blueprint(entrepreneur_bp)
app.register_blueprint(notifications_bp)
app.register_error_handler(Problem, problem_response)


@app.after_request
def private_responses(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    if response.mimetype in {"text/html", "application/json"}:
        response.headers["Cache-Control"] = "no-store"
    return response

@app.errorhandler(HTTPException)
def format_http_error(error):
    if request.path.startswith("/api/"):
        return jsonify(error=error.name), error.code
    return error


@app.errorhandler(RequestEntityTooLarge)
def upload_limit(_error):
    return problem_response(Problem("The submission exceeds the upload size limit.", 413))


@app.template_filter("display_date")
def display_date(value):
    return date.fromisoformat(value).strftime("%d %b %Y") if value else ""


@app.route("/")
@login_required("entrepreneur")
def dashboard():
    return render_template("dashboard.html", **dashboard_context())

@app.route("/application")
@login_required("entrepreneur")
def application():
    return render_template("application.html", **application_form_context())

@app.route("/admin")
@login_required("administrator")
def admin_dashboard():
    return render_template("admin_dashboard.html")

@app.route("/officer")
@login_required("department_officer")
def officer_dashboard():
    return render_template("officer_dashboard.html")

if __name__ == "__main__":
    app.run()
