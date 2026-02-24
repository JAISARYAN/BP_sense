from flask import Flask, request, jsonify, render_template, send_file, session, redirect, url_for
import sqlite3
import datetime
import os
from datetime import date, timedelta
import matplotlib
matplotlib.use('Agg')  # Use non-GUI backend
import matplotlib.pyplot as plt
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
import hashlib
import secrets

DB_PATH = "bpsense.db"

app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = 'your-secret-key-change-this'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 hour

# --- DB init ---
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Drop old tables if they exist (to handle schema changes)
    c.execute('DROP TABLE IF EXISTS readings')
    c.execute('DROP TABLE IF EXISTS users')
    
    # Create users table
    c.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            phone TEXT,
            full_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create readings table
    c.execute('''
        CREATE TABLE readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            systolic INTEGER,
            diastolic INTEGER,
            pulse INTEGER,
            reading_date TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    conn.commit()
    conn.close()

# ================= AUTH =================
def hash_password(password):
    """Hash password with SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            data = request.get_json()
            email = data.get("email", "").strip()
            password = data.get("password", "")
            full_name = data.get("full_name", "").strip()
            phone = data.get("phone", "").strip()
            
            # Validation
            if not email or "@" not in email:
                return jsonify({"status": "error", "error": "Invalid email"}), 400
            if not password or len(password) < 6:
                return jsonify({"status": "error", "error": "Password must be at least 6 characters"}), 400
            if not full_name:
                return jsonify({"status": "error", "error": "Full name is required"}), 400
            
            # Check if email already exists
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("SELECT id FROM users WHERE email = ?", (email,))
            if c.fetchone():
                conn.close()
                return jsonify({"status": "error", "error": "Email already registered"}), 400
            
            # Create new user
            hashed_pwd = hash_password(password)
            c.execute("""
                INSERT INTO users (email, password, full_name, phone)
                VALUES (?, ?, ?, ?)
            """, (email, hashed_pwd, full_name, phone))
            conn.commit()
            user_id = c.lastrowid
            conn.close()
            
            # Set session
            session["user_id"] = user_id
            session["email"] = email
            session["full_name"] = full_name
            session.permanent = True
            
            return jsonify({"status": "success", "message": "Registration successful!"})
        except Exception as e:
            return jsonify({"status": "error", "error": str(e)}), 500
    
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            data = request.get_json()
            email = data.get("email", "").strip()
            password = data.get("password", "")
            
            if not email or not password:
                return jsonify({"status": "error", "error": "Email and password required"}), 400
            
            # Check user credentials
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            hashed_pwd = hash_password(password)
            c.execute("SELECT id, email, full_name FROM users WHERE email = ? AND password = ?", 
                     (email, hashed_pwd))
            user = c.fetchone()
            conn.close()
            
            if not user:
                return jsonify({"status": "error", "error": "Invalid email or password"}), 401
            
            # Set session
            session["user_id"] = user[0]
            session["email"] = user[1]
            session["full_name"] = user[2]
            session.permanent = True
            
            return jsonify({"status": "success", "message": "Login successful!"})
        except Exception as e:
            return jsonify({"status": "error", "error": str(e)}), 500
    
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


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
        return jsonify({"status": "error", "error": "Unauthorized"}), 401

    try:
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
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

@app.route("/api/readings")
def get_readings():
    if "user_id" not in session:
        return jsonify([])

    try:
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
    except Exception as e:
        return jsonify({"error": str(e)}), 500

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
    try:
        if "user_id" not in session:
            return redirect("/login")

        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()

        today = date.today()
        last_week = today - timedelta(days=7)

        c.execute("""
            SELECT reading_date, systolic, diastolic, pulse
            FROM readings
            WHERE user_id=? AND reading_date >= ?
            ORDER BY reading_date ASC
        """, (session["user_id"], last_week.isoformat()))

        rows = c.fetchall()
        
        # Get user info
        c.execute("SELECT full_name FROM users WHERE id = ?", (session["user_id"],))
        user_info = c.fetchone()
        user_name = user_info[0] if user_info else "User"
        
        conn.close()

        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        
        # Color definitions (normalized to 0-1 range)
        primary_color = (0.4, 0.495, 0.918)      # Purple
        success_color = (0.063, 0.725, 0.506)    # Green
        warning_color = (0.961, 0.620, 0.043)    # Orange
        danger_color = (0.937, 0.267, 0.267)     # Red
        text_dark = (0.2, 0.2, 0.2)              # Dark gray
        text_light = (0.6, 0.6, 0.6)             # Light gray

        # ===== PAGE 1: HEADER & SUMMARY =====
        
        # Beautiful header with gradient effect
        pdf.setFillColorRGB(*primary_color)
        pdf.rect(0, height - 100, width, 100, fill=1)
        
        # Header text
        pdf.setFont("Helvetica-Bold", 32)
        pdf.setFillColorRGB(1, 1, 1)
        pdf.drawString(50, height - 50, "BP SENSE")
        
        pdf.setFont("Helvetica", 11)
        pdf.setFillColorRGB(0.862, 0.862, 1)
        pdf.drawString(50, height - 70, "Weekly Blood Pressure Health Report")
        
        # Date info
        pdf.setFont("Helvetica-Bold", 10)
        pdf.setFillColorRGB(1, 1, 1)
        pdf.drawRightString(width - 50, height - 50, f"Generated: {today.strftime('%B %d, %Y')}")

        y_pos = height - 130

        # User name
        pdf.setFont("Helvetica", 10)
        pdf.setFillColorRGB(*text_dark)
        pdf.drawString(50, y_pos, f"Patient: {user_name}")
        y_pos -= 30

        # Summary section
        pdf.setFont("Helvetica-Bold", 14)
        pdf.setFillColorRGB(*primary_color)
        pdf.drawString(50, y_pos, "Weekly Summary")
        y_pos -= 25

        if rows:
            avg_sys = sum(r[1] for r in rows) // len(rows)
            avg_dia = sum(r[2] for r in rows) // len(rows)
            avg_pulse = sum(r[3] for r in rows) // len(rows)
            max_sys = max(r[1] for r in rows)
            min_sys = min(r[1] for r in rows)
            
            # Determine status
            if avg_sys >= 140:
                status = "HIGH"
                status_color = danger_color
            elif avg_sys >= 120:
                status = "ELEVATED"
                status_color = warning_color
            else:
                status = "NORMAL"
                status_color = success_color

            # Key metrics boxes
            pdf.setFont("Helvetica-Bold", 11)
            pdf.setFillColorRGB(*primary_color)
            
            # Average BP box
            pdf.rect(50, y_pos - 60, 110, 50, stroke=1, fill=0)
            pdf.setFillColorRGB(*primary_color)
            pdf.drawString(60, y_pos - 20, "Average BP")
            pdf.setFont("Helvetica-Bold", 18)
            pdf.drawString(70, y_pos - 45, f"{avg_sys}/{avg_dia}")
            
            # Status box
            pdf.setFont("Helvetica", 10)
            pdf.rect(170, y_pos - 60, 110, 50, stroke=1, fill=1)
            pdf.setFillColorRGB(*status_color)
            pdf.rect(170, y_pos - 60, 110, 50, stroke=1, fill=1)
            pdf.setFillColorRGB(1, 1, 1)
            pdf.drawString(180, y_pos - 20, "Status")
            pdf.setFont("Helvetica-Bold", 14)
            pdf.drawString(190, y_pos - 45, status)
            
            # Readings count box
            pdf.setFont("Helvetica", 10)
            pdf.setFillColorRGB(1, 1, 1)
            pdf.rect(290, y_pos - 60, 110, 50, stroke=1, fill=0)
            pdf.setFillColorRGB(*text_dark)
            pdf.drawString(300, y_pos - 20, "Readings")
            pdf.setFont("Helvetica-Bold", 18)
            pdf.drawString(320, y_pos - 45, str(len(rows)))
            
            # Average Pulse box
            pdf.setFont("Helvetica", 10)
            pdf.rect(410, y_pos - 60, 110, 50, stroke=1, fill=0)
            pdf.setFillColorRGB(*primary_color)
            pdf.drawString(420, y_pos - 20, "Avg Pulse")
            pdf.setFont("Helvetica-Bold", 18)
            pdf.drawString(435, y_pos - 45, f"{avg_pulse} bpm")

            y_pos -= 90

            # Detailed metrics
            pdf.setFont("Helvetica-Bold", 11)
            pdf.setFillColorRGB(*primary_color)
            pdf.drawString(50, y_pos, "Detailed Metrics")
            y_pos -= 20

            pdf.setFont("Helvetica", 10)
            pdf.setFillColorRGB(*text_dark)
            metrics = [
                f"• Highest Systolic: {max_sys} mmHg",
                f"• Lowest Systolic: {min_sys} mmHg",
                f"• Average Diastolic: {avg_dia} mmHg",
                f"• Total Readings This Week: {len(rows)}"
            ]
            for metric in metrics:
                pdf.drawString(60, y_pos, metric)
                y_pos -= 15

            y_pos -= 10

            # Blood Pressure Category Reference
            pdf.setFont("Helvetica-Bold", 11)
            pdf.setFillColorRGB(*primary_color)
            pdf.drawString(50, y_pos, "BP Category Reference")
            y_pos -= 18

            pdf.setFont("Helvetica", 9)
            categories = [
                ("Normal", "Less than 120/80", success_color),
                ("Elevated", "120-139 / 80-89", warning_color),
                ("High (Stage 1)", "140-159 / 90-99", warning_color),
                ("High (Stage 2)", "160 or higher / 100+", danger_color)
            ]
            
            for cat_name, cat_range, cat_color in categories:
                pdf.setFillColorRGB(*cat_color)
                pdf.rect(60, y_pos - 12, 10, 10, fill=1)
                pdf.setFillColorRGB(*text_dark)
                pdf.drawString(75, y_pos - 8, f"{cat_name}: {cat_range}")
                y_pos -= 18

            y_pos -= 10

            # Health Recommendations
            pdf.setFont("Helvetica-Bold", 11)
            pdf.setFillColorRGB(*primary_color)
            pdf.drawString(50, y_pos, "Health Recommendations")
            y_pos -= 18

            pdf.setFont("Helvetica", 9)
            if status == "HIGH":
                recommendations = [
                    "• Consult your doctor for professional advice",
                    "• Reduce sodium (salt) intake",
                    "• Increase physical activity (150 min/week)",
                    "• Reduce stress and get adequate sleep",
                    "• Limit alcohol consumption",
                    "• Consider medication if prescribed"
                ]
            elif status == "ELEVATED":
                recommendations = [
                    "• Monitor your blood pressure regularly",
                    "• Reduce sodium intake",
                    "• Maintain healthy weight",
                    "• Exercise regularly (at least 30 min/day)",
                    "• Manage stress through relaxation",
                    "• Follow up with your doctor"
                ]
            else:
                recommendations = [
                    "• Continue maintaining your healthy lifestyle",
                    "• Stay physically active",
                    "• Keep sodium intake low",
                    "• Maintain a healthy diet",
                    "• Regular check-ups are recommended",
                    "• Keep monitoring your blood pressure"
                ]

            for rec in recommendations:
                if y_pos < 100:
                    pdf.showPage()
                    y_pos = height - 60
                pdf.drawString(60, y_pos, rec)
                y_pos -= 12

        else:
            pdf.setFont("Helvetica", 11)
            pdf.setFillColorRGB(*text_dark)
            pdf.drawString(50, y_pos, "No readings recorded for this week. Start tracking your blood pressure!")

        # ===== PAGE 2: DETAILED READINGS =====
        pdf.showPage()
        
        y_pos = height - 60
        pdf.setFont("Helvetica-Bold", 14)
        pdf.setFillColorRGB(*primary_color)
        pdf.drawString(50, y_pos, "All Readings This Week")
        y_pos -= 30

        if rows:
            # Table header
            pdf.setFont("Helvetica-Bold", 10)
            pdf.setFillColorRGB(1, 1, 1)
            pdf.setFillColorRGB(*primary_color)
            pdf.rect(50, y_pos - 20, width - 100, 20, fill=1)
            pdf.setFillColorRGB(1, 1, 1)
            pdf.drawString(60, y_pos - 15, "Date")
            pdf.drawString(130, y_pos - 15, "Systolic")
            pdf.drawString(220, y_pos - 15, "Diastolic")
            pdf.drawString(310, y_pos - 15, "Pulse")
            pdf.drawString(380, y_pos - 15, "Status")
            
            y_pos -= 25

            # Table rows
            pdf.setFont("Helvetica", 9)
            for i, row in enumerate(rows):
                reading_date, systolic, diastolic, pulse = row
                
                # Determine row color
                if systolic >= 140 or diastolic >= 90:
                    row_color = danger_color
                    status_text = "High"
                elif systolic >= 120 or diastolic >= 80:
                    row_color = warning_color
                    status_text = "Elevated"
                else:
                    row_color = success_color
                    status_text = "Normal"

                # Alternate row background
                if i % 2 == 0:
                    pdf.setFillColorRGB(0.96, 0.965, 0.98)
                    pdf.rect(50, y_pos - 15, width - 100, 18, fill=1)

                pdf.setFillColorRGB(*text_dark)
                pdf.drawString(60, y_pos - 10, reading_date)
                pdf.drawString(140, y_pos - 10, f"{systolic}")
                pdf.drawString(230, y_pos - 10, f"{diastolic}")
                pdf.drawString(320, y_pos - 10, f"{pulse}")
                
                pdf.setFillColorRGB(*row_color)
                pdf.drawString(380, y_pos - 10, status_text)

                y_pos -= 18

                if y_pos < 60:
                    pdf.showPage()
                    y_pos = height - 60

        # Footer
        pdf.setFont("Helvetica", 8)
        pdf.setFillColorRGB(*text_light)
        pdf.drawString(50, 30, "BP Sense 2026 - Health Monitoring System | Personal health monitoring report")
        pdf.drawRightString(width - 50, 30, "Keep tracking, stay healthy!")

        pdf.save()
        buffer.seek(0)

        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"BP_Sense_Report_{today.strftime('%Y-%m-%d')}.pdf",
            mimetype="application/pdf"
        )
    except Exception as e:
        print(f"Error generating PDF: {str(e)}")
        import traceback
        traceback.print_exc()
        return f"Error generating PDF: {str(e)}", 500

# ================= RUN =================
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
