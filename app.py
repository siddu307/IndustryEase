
from flask import Flask, render_template

app = Flask(__name__)

@app.route("/")
def dashboard():
    return render_template("dashboard.html")

@app.route("/application")
def application():
    return render_template("application.html")

@app.route("/admin")
def admin_dashboard():
    return render_template("admin_dashboard.html")

@app.route("/officer")
def officer_dashboard():
    return render_template("officer_dashboard.html")

if __name__ == "__main__":
    app.run(debug=True)
