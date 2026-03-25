from flask import Flask, render_template, request, jsonify, Response
import cv2
import sqlite3
import os
import base64
import numpy as np
from datetime import datetime, date
import json

app = Flask(__name__)

KNOWN_FACES_DIR = 'known_faces'
os.makedirs(KNOWN_FACES_DIR, exist_ok=True)

# ✅ SMS FUNCTION (ADDED)
def send_sms(phone, message):
    print(f"📩 SMS to {phone}: {message}")

# ─── DATABASE SETUP ───────────────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect('attendance.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS employees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    department TEXT,
                    phone TEXT,
                    photo_path TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS attendance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    employee_id INTEGER,
                    name TEXT,
                    department TEXT,
                    date TEXT,
                    entry_time TEXT,
                    exit_time TEXT,
                    status TEXT,
                    punctuality TEXT,
                    FOREIGN KEY(employee_id) REFERENCES employees(id))''')
    conn.commit()
    conn.close()

init_db()

# ─── PUNCTUALITY LOGIC ────────────────────────────────────────────────────────
def get_punctuality(entry_time_str):
    try:
        entry = datetime.strptime(entry_time_str, "%H:%M:%S")
        if entry.hour < 9:
            return "On Time 🟢"
        elif entry.hour < 10:
            return "Late 🟡"
        else:
            return "Very Late 🔴"
    except:
        return "Unknown"

# ─── MONTHLY ACHIEVEMENT ──────────────────────────────────────────────────────
def get_achievement(attendance_pct):
    if attendance_pct == 100:
        return "🏆 Perfect Attendance!"
    elif attendance_pct >= 80:
        return "🌟 Great Job!"
    else:
        return "💪 Keep it up!"

# ─── ROUTES ───────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    conn = sqlite3.connect('attendance.db')
    c = conn.cursor()
    today = date.today().strftime("%Y-%m-%d")

    c.execute("SELECT * FROM attendance WHERE date=? ORDER BY entry_time DESC", (today,))
    today_records = c.fetchall()

    c.execute("SELECT COUNT(*) FROM employees")
    total_employees = c.fetchone()[0]

    month = date.today().strftime("%Y-%m")
    c.execute("SELECT name, COUNT(*) FROM attendance WHERE date LIKE ? GROUP BY name", (f"{month}%",))
    monthly_data = c.fetchall()

    working_days = 26
    achievements = {}
    for name, days in monthly_data:
        pct = round((days / working_days) * 100)
        achievements[name] = {"pct": pct, "badge": get_achievement(pct)}

    c.execute("""SELECT date, COUNT(*) FROM attendance 
                 GROUP BY date ORDER BY date DESC LIMIT 7""")
    chart_raw = c.fetchall()
    chart_labels = [r[0] for r in reversed(chart_raw)]
    chart_values = [r[1] for r in reversed(chart_raw)]

    conn.close()
    return render_template('index.html',
                           today_records=today_records,
                           total_employees=total_employees,
                           achievements=achievements,
                           chart_labels=json.dumps(chart_labels),
                           chart_values=json.dumps(chart_values),
                           today=today)

@app.route('/enroll', methods=['GET', 'POST'])
def enroll():
    if request.method == 'POST':
        name = request.form.get('name')
        department = request.form.get('department')
        phone = request.form.get('phone')
        photo_data = request.form.get('photo')

        if not name or not photo_data:
            return jsonify({"success": False, "message": "Name and photo required"})

        photo_bytes = base64.b64decode(photo_data.split(',')[1])
        photo_path = os.path.join(KNOWN_FACES_DIR, f"{name}.jpg")
        with open(photo_path, 'wb') as f:
            f.write(photo_bytes)

        conn = sqlite3.connect('attendance.db')
        c = conn.cursor()
        c.execute("INSERT INTO employees (name, department, phone, photo_path) VALUES (?,?,?,?)",
                  (name, department, phone, photo_path))
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": f"{name} enrolled successfully!"})

    return render_template('enroll.html')

@app.route('/mark', methods=['GET', 'POST'])
def mark():
    if request.method == 'POST':
        photo_data = request.form.get('photo')
        action = request.form.get('action', 'entry')

        if not photo_data:
            return jsonify({"success": False, "message": "No photo received"})

        photo_bytes = base64.b64decode(photo_data.split(',')[1])
        np_arr = np.frombuffer(photo_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)

        if len(faces) == 0:
            return jsonify({"success": False, "message": "No face detected. Please try again."})

        matched_name = None
        best_score = float('inf')

        for filename in os.listdir(KNOWN_FACES_DIR):
            if not filename.endswith('.jpg'):
                continue
            known_path = os.path.join(KNOWN_FACES_DIR, filename)
            known_img = cv2.imread(known_path, cv2.IMREAD_GRAYSCALE)
            if known_img is None:
                continue

            known_resized = cv2.resize(known_img, (100, 100))
            captured_gray = cv2.resize(gray, (100, 100))

            diff = np.mean(np.abs(known_resized.astype(float) - captured_gray.astype(float)))

            if diff < best_score:
                best_score = diff
                matched_name = filename.replace('.jpg', '')

        if best_score > 50:
            return jsonify({"success": False, "message": "Face not recognized. Please enroll first."})

        conn = sqlite3.connect('attendance.db')
        c = conn.cursor()

        # ✅ FETCH PHONE ALSO
        c.execute("SELECT department, phone FROM employees WHERE name=?", (matched_name,))
        emp = c.fetchone()
        matched_dept = emp[0] if emp else "Unknown"
        phone = emp[1] if emp else None

        today = date.today().strftime("%Y-%m-%d")
        now = datetime.now().strftime("%H:%M:%S")

        if action == 'entry':
            punctuality = get_punctuality(now)

            c.execute("SELECT id FROM attendance WHERE name=? AND date=?", (matched_name, today))
            existing = c.fetchone()
            if existing:
                conn.close()
                return jsonify({"success": False, "message": f"{matched_name} already marked present today!"})

            c.execute("""INSERT INTO attendance (name, department, date, entry_time, status, punctuality)
                         VALUES (?,?,?,?,?,?)""",
                      (matched_name, matched_dept, today, now, 'Present', punctuality))
            conn.commit()
            conn.close()

            # ✅ SEND SMS
            if phone:
                message = f"Hi {matched_name}, you are marked present today at {now} on {today}"
                send_sms(phone, message)

            return jsonify({"success": True,
                            "message": f"✅ Welcome {matched_name}! Marked Present — {punctuality}",
                            "name": matched_name})

        else:
            c.execute("""UPDATE attendance SET exit_time=? 
                         WHERE name=? AND date=? AND exit_time IS NULL""",
                      (now, matched_name, today))
            conn.commit()
            conn.close()

            # ✅ SEND SMS
            if phone:
                message = f"Goodbye {matched_name}, your exit time is {now} on {today}"
                send_sms(phone, message)

            return jsonify({"success": True,
                            "message": f"👋 Goodbye {matched_name}! Exit recorded at {now}",
                            "name": matched_name})

    return render_template('mark.html')

@app.route('/report')
def report():
    conn = sqlite3.connect('attendance.db')
    c = conn.cursor()
    c.execute("SELECT * FROM attendance ORDER BY date DESC, entry_time DESC")
    records = c.fetchall()
    conn.close()
    return render_template('report.html', records=records)

@app.route('/employees')
def employees():
    conn = sqlite3.connect('attendance.db')
    c = conn.cursor()
    c.execute("SELECT * FROM employees")
    emps = c.fetchall()
    conn.close()
    return render_template('employees.html', employees=emps)

if __name__ == '__main__':
    app.run(debug=True)