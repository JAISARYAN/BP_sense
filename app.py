from flask import Flask, request, jsonify, render_template
import sqlite3
import datetime
import os

DB_PATH = "bpsense.db"

app = Flask(__name__, template_folder='templates', static_folder='static')

# --- DB init ---
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            systolic INTEGER,
            diastolic INTEGER,
            pulse INTEGER,
            sleep REAL,
            steps INTEGER,
            stress INTEGER,
            created_at TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# --- Home route (serves templates/index.html) ---
@app.route('/')
def home():
    # if you have templates/index.html this will return it, otherwise a small message
    try:
        return render_template('index.html')
    except Exception:
        return "Backend running. No template found."

# --- Add reading ---
@app.route('/api/add_reading', methods=['POST'])
def add_reading():
    data = request.json or {}
    if 'systolic' not in data or 'diastolic' not in data:
        return jsonify({"error": "systolic and diastolic required"}), 400

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    created_at = data.get('datetime') or datetime.datetime.now().isoformat()
    c.execute('''INSERT INTO readings (systolic, diastolic, pulse, sleep, steps, stress, created_at)
                 VALUES (?, ?, ?, ?, ?, ?, ?)''', (
                     int(data.get('systolic')),
                     int(data.get('diastolic')),
                     int(data.get('pulse')) if data.get('pulse') not in (None, '') else None,
                     float(data.get('sleep')) if data.get('sleep') not in (None, '') else None,
                     int(data.get('steps')) if data.get('steps') not in (None, '') else None,
                     int(data.get('stress')) if data.get('stress') not in (None, '') else None,
                     created_at
                 ))
    conn.commit()
    conn.close()
    return jsonify({"message": "Reading added successfully"})

# --- Get all readings ---
@app.route('/api/readings', methods=['GET'])
def get_readings():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, systolic, diastolic, pulse, sleep, steps, stress, created_at FROM readings ORDER BY datetime(created_at) ASC")
    rows = c.fetchall()
    conn.close()
    readings = []
    for row in rows:
        readings.append({
            "id": row[0],
            "systolic": row[1],
            "diastolic": row[2],
            "pulse": row[3],
            "sleep": row[4],
            "steps": row[5],
            "stress": row[6],
            "datetime": row[7]
        })
    return jsonify(readings)

# --- Delete reading ---
@app.route('/api/delete/<int:id>', methods=['DELETE'])
def delete_reading(id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM readings WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Reading deleted"})

# --- Weekly summary ---
@app.route('/api/summary', methods=['GET'])
def summary():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    seven_days_ago = (datetime.datetime.now() - datetime.timedelta(days=7)).isoformat()
    c.execute("""
        SELECT systolic, diastolic, sleep, steps, stress
        FROM readings
        WHERE datetime(created_at) >= datetime(?)
        ORDER BY created_at ASC
    """, (seven_days_ago,))
    rows = c.fetchall()
    conn.close()

    if not rows:
        return jsonify({"message": "No data"})

    avg_sys = sum(r[0] for r in rows) / len(rows)
    avg_dia = sum(r[1] for r in rows) / len(rows)
    sleeps = [r[2] for r in rows if r[2] is not None]
    steps = [r[3] for r in rows if r[3] is not None]
    stress = [r[4] for r in rows if r[4] is not None]
    avg_sleep = (sum(sleeps) / len(sleeps)) if sleeps else None
    avg_steps = (sum(steps) / len(steps)) if steps else None
    avg_stress = (sum(stress) / len(stress)) if stress else None

    tip = ""
    if avg_sys > 130 or avg_dia > 80:
        tip = "Your BP is high on average. Try reducing salt, managing stress, and improving sleep."
    elif avg_sleep is not None and avg_sleep < 6:
        tip = "Low sleep is affecting your BP. Try sleeping 7+ hours."
    elif avg_steps is not None and avg_steps < 4000:
        tip = "Walking more can help reduce BP. Aim for 5000+ steps."
    else:
        tip = "Great! Your BP patterns look stable. Keep logging regularly."

    return jsonify({
        "avg_systolic": avg_sys,
        "avg_diastolic": avg_dia,
        "avg_sleep": avg_sleep,
        "avg_steps": avg_steps,
        "avg_stress": avg_stress,
        "tip": tip
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)
