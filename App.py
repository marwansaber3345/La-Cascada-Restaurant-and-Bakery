from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from functools import wraps
import requests
import os

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///reservations.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "restaurant_secret_key"

db = SQLAlchemy(app)

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "password"

cnt=0

class Reservation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(12), nullable=False)
    date = db.Column(db.String(20), nullable=False)
    time = db.Column(db.String(20), nullable=False)
    message = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Reservation {self.name}>"


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


@app.route("/")
def home():
    return render_template("Home.html")


@app.route("/menu")
def menu():
    return render_template("menu.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/reservation")
def reservation_page():
    return render_template("reservation.html")


@app.route("/reserve", methods=["POST"])
def handle_reserve():
    res_data = {
        "name": request.form.get("name"),
        "email": request.form.get("email"),
        "phone": request.form.get("phone"),
        "date": request.form.get("date"),
        "time": request.form.get("time"),
        "message": request.form.get("message"),
    }
    try:
        pa_url = "https://defaultd6dccdf42d0e4688a8a88c9dae615c.83.environment.api.powerplatform.com:443/powerautomate/automations/direct/workflows/b586997ea7624ae9987b68ecd0f3a76e/triggers/manual/paths/invoke?api-version=1&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0&sig=CWiOivUVsy-5pVyodBvNw6EUAvy_4zYiUtChoZLDi_U"
        requests.post(pa_url, json=res_data)
        print("Power Automate triggered successfully!")
    except Exception as e:
        print(f"Error: {e}")
    return redirect(url_for("reservation_page"))


@app.route("/webhook/approve", methods=["POST"])
def approve_reservation():
    data = request.get_json()
    if not data:
        return {"status": "error", "message": "No data received"}, 400
    new_res = Reservation(
        name=data.get("name"),
        email=data.get("email"),
        phone=data.get("phone"),
        date=data.get("date"),
        time=data.get("time"),
        message=data.get("message"),
    )
    try:
        db.session.add(new_res)
        db.session.commit()
        return {"status": "success", "message": "Reservation added to DB"}, 200
    except Exception as e:
        db.session.rollback()
        return {"status": "error", "message": "Failed to save to DB"}, 500

@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if session.get("logged_in"):
        return redirect(url_for("view_reservations"))

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("view_reservations"))
        else:
            flash("Invalid username or password.", "error")

    return render_template("login.html")


@app.route("/admin/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/admin/reservations")     
@login_required
def view_reservations():
    all_res = Reservation.query.order_by(Reservation.timestamp.asc()).all()
    return render_template("AdminRes.html", reservations=all_res)


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)