from flask import Flask, render_template, request, redirect, url_for, session
import requests
import os

API_BASE = os.environ.get("API_BASE", "http://127.0.0.1:8000")
SECRET_KEY = os.environ.get("FLASK_SECRET", "change-this-flask-secret")

app = Flask(__name__)
app.secret_key = SECRET_KEY

def api_headers():
    token = session.get("access_token")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers

@app.route("/")
def index():
    if "access_token" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("calendar_page"))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        payload = {"email": request.form["email"], "password": request.form["password"], "nickname": "user"}
        r = requests.post(f"{API_BASE}/auth/login", json=payload, timeout=10)
        if r.ok:
            session["access_token"] = r.json()["access_token"]
            return redirect(url_for("calendar_page"))
    return render_template("login.html", api_base=API_BASE)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        payload = {"email": request.form["email"], "password": request.form["password"], "nickname": request.form["nickname"]}
        r = requests.post(f"{API_BASE}/auth/register", json=payload, timeout=10)
        if r.ok:
            session["access_token"] = r.json()["access_token"]
            return redirect(url_for("calendar_page"))
    return render_template("register.html", api_base=API_BASE)

@app.route("/calendar")
def calendar_page():
    token = session.get("access_token", "")
    return render_template("calendar.html", api_base=API_BASE, access_token=token)

if __name__ == "__main__":
    app.run(debug=True, port=5000)