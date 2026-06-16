# GuardTimeX Ultimate

## Overview

GuardTimeX Ultimate is an AI-powered Smart Attendance and Surveillance System designed for educational institutions.

The system automates attendance using Face Recognition while providing advanced security features like Liveness Detection, Timetable Automation, Analytics, and Classroom Surveillance.

---

## Features

- Face Recognition Based Attendance
- Liveness Detection (Anti-Spoof Protection)
- Automated Timetable Management
- Student & Faculty Management
- Classroom Surveillance
- Attendance Analytics Dashboard
- Emotion & Behavior Monitoring
- Attendance Database Management
- Real-Time Monitoring

---

## Tech Stack

Backend:
- Python

AI & Computer Vision:
- OpenCV
- Face Recognition
- NumPy

Frontend:
- Streamlit

Database:
- SQLite

---

## Project Structure

```text
GuardTimeX_Ultimate/

├── app.py
├── analytics.py
├── config.py
├── db.py
├── face_encodings_store.py
├── liveness.py
├── run_surveillance.py
├── surveillance.py
├── timetable.py
├── timetable.csv
├── requirements.txt
├── README.md

├── data/
├── dataset/
│   ├── students/
│   └── professors/

└── static/
```

## Installation

Clone the repository:

```bash
git clone https://github.com/subodhkanoujiya4/GuardTimeX-Ultimate.git

cd GuardTimeX-Ultimate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
streamlit run app.py
```

Run surveillance:

```bash
python run_surveillance.py
```

---

## Future Enhancements

- Mobile App Integration
- Cloud Deployment
- Multi-Campus Support
- QR Attendance Backup
- SMS Notifications
- Email Alerts
- Advanced Reports

---

## Author

Subodh Kanoujiya

LinkedIn: https://www.linkedin.com/in/subodh-kanoujiya-1480b425b/

GitHub: https://github.com/subodhkanoujiya4
