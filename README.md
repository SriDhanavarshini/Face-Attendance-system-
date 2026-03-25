Face-Attendance-system-
# SmartAttend — AI-Powered Face Recognition Attendance System

A smart attendance system built with Python, Flask, and OpenCV that uses face recognition to automatically mark employee attendance with entry/exit times, punctuality tracking, and monthly achievement badges.

---

## Features

- **Face Enrollment** — Register employees with name, department, phone, and face photo
- **Face Recognition Attendance** — Mark entry and exit by simply looking at the camera
- **Punctuality Tracking** — On Time 🟢 / Late 🟡 / Very Late 🔴
- **Monthly Achievements** — 🏆 Perfect Attendance / 🌟 Great Job / 💪 Keep it up
- **Live Dashboard** — Real-time stats, today's attendance, attendance trend chart
- **Full Report** — Complete attendance history with entry/exit times
- **Employee Directory** — View all enrolled employees

---

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core language |
| Flask | Web framework |
| OpenCV | Face detection and recognition |
| SQLite | Database for attendance records |
| Bootstrap 5 | Responsive UI |
| Chart.js | Attendance trend charts |

---

## How to Run

1. Install dependencies
```bash
pip install flask opencv-python numpy
```

2. Run the application
```bash
python app.py
```

3. Open browser
```
http://localhost:5000
```

---

## How it Works

1. **Enroll** — Employee stands in front of webcam, fills their details, photo is captured and saved
2. **Mark Entry** — Employee looks at webcam, OpenCV detects face, compares with enrolled faces, marks present with timestamp
3. **Mark Exit** — Same process records exit time
4. **Dashboard** — Shows real-time stats, punctuality, monthly achievements, and 7-day trend chart

---

## Approach

- Face detection using OpenCV Haar Cascade Classifier
- Face matching using pixel-level similarity comparison
- SQLite database stores all employee and attendance records
- Flask serves the web dashboard with Jinja2 templates
- Bootstrap 5 for mobile-responsive UI

## Challenges Faced

- Handling varied lighting conditions for face recognition
- Preventing duplicate attendance entries for the same day
- Real-time webcam capture through browser using JavaScript getUserMedia API

---

## Author

**Sri Dhana Varshini**  
CSE Graduate — Sathyabama Institute of Science and Technology  
Chennai, India
