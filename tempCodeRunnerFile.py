from flask import Flask, request, jsonify, render_template, send_file, session, redirect, url_for
import sqlite3
from datetime import date, datetime, timedelta
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import matplotlib
matplotlib.use("Agg")  # ✅ Headless backend (NO GUI)
import matplotlib.pyplot as plt
import io
import hashlib

app = Flask(__name__)
app.secret_key = "bp_sense_secret_key"
DB_PATH = "bp.db"

# ================= DATABASE =================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Users
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)

    # Readings (linked to user)
    c.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            systolic INTEGER,
            diastolic INTEGER,
            pulse INTEGER,
            reading_date TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()

# ================= AUTH =================


# ================= UI =================
@app.route("/")
def index():
    if "user_id" not in session:
        return redirect("/login")
    return render_template("index.html")

# ================= API =================
@app.route("/api/add", methods=["POST"])
def add_reading():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json()
    reading_date = data.get("reading_date") or date.today().isoformat()

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT INTO readings (user_id, systolic, diastolic, pulse, reading_date)
        VALUES (?, ?, ?, ?, ?)
    """, (
        session["user_id"],
        int(data["systolic"]),
        int(data["diastolic"]),
        int(data["pulse"]),
        reading_date
    ))
    conn.commit()
    conn.close()

    return jsonify({"status": "success"})

@app.route("/api/readings")
def get_readings():
    if "user_id" not in session:
        return jsonify([])

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT reading_date, systolic, diastolic, pulse
        FROM readings
        WHERE user_id=?
        ORDER BY reading_date ASC
    """, (session["user_id"],))
    rows = c.fetchall()
    conn.close()

    return jsonify(rows)

# ================= CHART ENGINE =================
def generate_bp_chart(rows):
    dates = [r[0] for r in rows]
    systolic = [r[1] for r in rows]

    plt.figure(figsize=(8, 4))
    plt.plot(dates, systolic, marker="o")

    # BP zones
    plt.axhspan(0, 120, alpha=0.08, label="Normal")
    plt.axhspan(120, 139, alpha=0.08, label="Stage 1")
    plt.axhspan(140, 200, alpha=0.08, label="Stage 2")

    plt.title("Systolic Blood Pressure Trend")
    plt.xlabel("Date")
    plt.ylabel("mmHg")
    plt.xticks(rotation=45)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="PNG")
    plt.close()
    buf.seek(0)
    return buf

# ================= PDF REPORT =================
@app.route("/weekly-report")
def weekly_report():
    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    today = datetime.today().date()
    last_week = today - timedelta(days=7)

    c.execute("""
        SELECT reading_date, systolic, diastolic, pulse
        FROM readings
        WHERE user_id=? AND reading_date >= ?
        ORDER BY reading_date ASC
    """, (session["user_id"], last_week.isoformat()))

    rows = c.fetchall()
    conn.close()

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(50, height - 60, "BP SENSE – Weekly Health Report")
    pdf.setFont("Helvetica", 11)
    pdf.drawRightString(width - 50, height - 60, str(today))

    pdf.line(50, height - 80, width - 50, height - 80)

    if rows:
        avg_sys = sum(r[1] for r in rows) // len(rows)
        avg_dia = sum(r[2] for r in rows) // len(rows)

        pdf.drawString(50, height - 120, f"Average BP: {avg_sys}/{avg_dia} mmHg")
        pdf.drawString(50, height - 140, f"Total Readings: {len(rows)}")

        pdf.showPage()
        chart = generate_bp_chart(rows)
        pdf.drawImage(ImageReader(chart), 50, height - 400, width=500, height=300)

    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="BP_Sense_Weekly_Report.pdf",
        mimetype="application/pdf"
    )

# ================= RUN =================
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
