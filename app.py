
import os
import json
import re
import sqlite3
import urllib.request
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, abort
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

app = Flask(__name__)
DATABASE = "scheduleease.db"


# =====================================
# DATABASE
# =====================================

def get_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = get_connection()
    connection.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            service TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            notes TEXT
        )
    """)
    connection.commit()
    connection.close()


# =====================================
# TIME FORMATTING
# =====================================

def format_time(time_value):
    """Convert stored 24-hour time into a readable 12-hour time."""
    try:
        return datetime.strptime(time_value, "%H:%M").strftime("%I:%M %p").lstrip("0")
    except (ValueError, TypeError):
        return time_value


def get_time_parts(time_value):
    """Split stored time into hour, minute, and AM/PM for edit forms."""
    try:
        parsed_time = datetime.strptime(time_value, "%H:%M")
        return {
            "hour": parsed_time.strftime("%I").lstrip("0"),
            "minute": parsed_time.strftime("%M"),
            "period": parsed_time.strftime("%p")
        }
    except (ValueError, TypeError):
        return {"hour": "9", "minute": "00", "period": "AM"}


def convert_form_time(form):
    """Convert 12-hour form selections into stored 24-hour time."""
    try:
        hour_number = int(form.get("hour", ""))
        minute_number = int(form.get("minute", ""))
        period = form.get("period", "")

        if not 1 <= hour_number <= 12:
            return None
        if not 0 <= minute_number <= 59:
            return None
        if period not in ["AM", "PM"]:
            return None

        if period == "AM":
            hour_24 = 0 if hour_number == 12 else hour_number
        else:
            hour_24 = 12 if hour_number == 12 else hour_number + 12

        return f"{hour_24:02d}:{minute_number:02d}"
    except (ValueError, TypeError):
        return None


app.jinja_env.filters["time12"] = format_time


# =====================================
# WEATHER API
# =====================================

def get_weather():
    api_key = os.getenv("WEATHER_API_KEY")
    if not api_key:
        return None

    url = (
        "https://api.weatherapi.com/v1/current.json"
        f"?key={api_key}&q=Auburn,Alabama&aqi=no"
    )

    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))

        return {
            "temperature": round(data["current"]["temp_f"]),
            "description": data["current"]["condition"]["text"],
            "icon_url": "https:" + data["current"]["condition"]["icon"]
        }
    except Exception as error:
        print("Weather API error:", error)
        return None


@app.context_processor
def inject_weather():
    return {"weather": get_weather()}


# =====================================
# AI SUMMARY
# =====================================

def clean_ai_summary(summary):
    summary = re.sub(r"^#+\s*", "", summary, flags=re.MULTILINE)
    summary = summary.replace("**", "").replace("__", "")
    summary = summary.replace("*", "").replace("_", "").replace("`", "")
    summary = summary.replace("(", "").replace(")", "")
    summary = re.sub(r"^\s*[-•]\s*", "• ", summary, flags=re.MULTILINE)
    summary = re.sub(r"[ \t]+", " ", summary)
    summary = re.sub(r"\n{3,}", "\n\n", summary)
    return summary.strip()


def load_appointments():
    connection = get_connection()
    appointments = connection.execute("""
        SELECT *
        FROM appointments
        ORDER BY date ASC, time ASC
    """).fetchall()
    connection.close()
    return appointments


# =====================================
# HOME
# =====================================

@app.route("/")
def home():
    return render_template("index.html")


# =====================================
# BOOK APPOINTMENT
# =====================================

@app.route("/book", methods=["GET", "POST"])
def book():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        service = request.form.get("service", "").strip()
        date = request.form.get("date", "")
        time = convert_form_time(request.form)
        notes = request.form.get("notes", "").strip()

        if not all([name, email, phone, service, date, time]):
            return render_template(
                "booking.html",
                error="Please complete all required fields and select a valid appointment time."
            )

        connection = get_connection()
        connection.execute("""
            INSERT INTO appointments
            (name, email, phone, service, date, time, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (name, email, phone, service, date, time, notes))
        connection.commit()
        connection.close()

        return render_template(
            "booking.html",
            success="Your appointment was submitted successfully!"
        )

    return render_template("booking.html")


# =====================================
# BUSINESS DASHBOARD
# =====================================

@app.route("/dashboard")
def dashboard():
    return render_template(
        "dashboard.html",
        appointments=load_appointments()
    )


# =====================================
# AI APPOINTMENT SUMMARY
# =====================================

@app.route("/ai-summary", methods=["POST"])
def ai_summary():
    appointments = load_appointments()

    if not appointments:
        return render_template(
            "dashboard.html",
            appointments=[],
            ai_error="There are no appointments to summarize yet."
        )

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return render_template(
            "dashboard.html",
            appointments=appointments,
            ai_error="OpenAI API key not found. Please check your .env file."
        )

    appointment_details = ""
    for appointment in appointments:
        appointment_details += (
            f"Service: {appointment['service']}, "
            f"Date: {appointment['date']}, "
            f"Time: {format_time(appointment['time'])}\n"
        )

    prompt = f"""
Review the following business appointments:

{appointment_details}

Create a short and professional business summary.

Include:
1. Total number of appointments.
2. Services customers are requesting.
3. Busy days or times, if noticeable.
4. One helpful scheduling recommendation.

FORMATTING RULES:
- Use plain text only.
- Do not use Markdown, asterisks, or hashtags.
- Do not use parentheses.
- Use 12-hour time with AM and PM.
- Use simple numbered sections.
- Keep the wording clear and easy to understand.
- Only use the information provided.
"""

    try:
        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model="gpt-5.4-nano",
            input=prompt
        )
        summary = clean_ai_summary(response.output_text)

        return render_template(
            "dashboard.html",
            appointments=appointments,
            ai_summary=summary
        )
    except Exception as error:
        print("OpenAI API error:", error)
        return render_template(
            "dashboard.html",
            appointments=appointments,
            ai_error="The AI summary could not be generated. Please check your API key and try again."
        )


# =====================================
# EDIT APPOINTMENT
# =====================================

@app.route("/edit/<int:appointment_id>", methods=["GET", "POST"])
def edit_appointment(appointment_id):
    connection = get_connection()
    appointment = connection.execute(
        "SELECT * FROM appointments WHERE id = ?",
        (appointment_id,)
    ).fetchone()

    if appointment is None:
        connection.close()
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        service = request.form.get("service", "").strip()
        date = request.form.get("date", "")
        time = convert_form_time(request.form)
        notes = request.form.get("notes", "").strip()

        if not all([name, email, phone, service, date, time]):
            time_parts = {
                "hour": request.form.get("hour", "9"),
                "minute": request.form.get("minute", "00"),
                "period": request.form.get("period", "AM")
            }
            connection.close()
            return render_template(
                "edit.html",
                appointment=appointment,
                time_parts=time_parts,
                error="Please complete all required fields and select a valid appointment time."
            )

        connection.execute("""
            UPDATE appointments
            SET name = ?, email = ?, phone = ?, service = ?,
                date = ?, time = ?, notes = ?
            WHERE id = ?
        """, (
            name, email, phone, service, date, time, notes, appointment_id
        ))
        connection.commit()
        connection.close()
        return redirect(url_for("dashboard"))

    time_parts = get_time_parts(appointment["time"])
    connection.close()

    return render_template(
        "edit.html",
        appointment=appointment,
        time_parts=time_parts
    )


# =====================================
# DELETE APPOINTMENT
# =====================================

@app.route("/delete/<int:appointment_id>", methods=["POST"])
def delete_appointment(appointment_id):
    connection = get_connection()
    connection.execute(
        "DELETE FROM appointments WHERE id = ?",
        (appointment_id,)
    )
    connection.commit()
    connection.close()
    return redirect(url_for("dashboard"))


# =====================================
# RUN APPLICATION
# =====================================

if __name__ == "__main__":
    initialize_database()
    app.run(debug=True, port=5511)
