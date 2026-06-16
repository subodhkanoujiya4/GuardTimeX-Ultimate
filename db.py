import sqlite3
from pathlib import Path
from datetime import datetime
from config import DB_NAME

def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def init_db():
    Path(DB_NAME).touch(exist_ok=True)
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS people (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id TEXT UNIQUE,
        name TEXT NOT NULL,
        role TEXT NOT NULL,
        department TEXT,
        image_path TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id TEXT,
        name TEXT,
        role TEXT,
        department TEXT,
        date TEXT,
        entry_time TEXT,
        exit_time TEXT,
        visible_minutes REAL,
        status TEXT,
        camera_id TEXT,
        subject TEXT,
        class_key TEXT,
        liveness_result TEXT,
        spoof_suspected INTEGER DEFAULT 0,
        emotion TEXT,
        behavior_flags TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS spoof_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT,
        person_id TEXT,
        name TEXT,
        camera_id TEXT,
        reason TEXT
    )
    """)

    conn.commit()
    conn.close()

def upsert_person(person_id, name, role, department, image_path):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO people(person_id, name, role, department, image_path)
        VALUES(?,?,?,?,?)
        ON CONFLICT(person_id) DO UPDATE SET
            name=excluded.name,
            role=excluded.role,
            department=excluded.department,
            image_path=excluded.image_path
    """, (person_id, name, role, department, image_path))
    conn.commit()
    conn.close()

def list_people():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT person_id, name, role, department, image_path FROM people ORDER BY role, name")
    rows = cur.fetchall()
    conn.close()
    return rows

def insert_or_get_inprogress(person_id, camera_id, subject, class_key):
    now = datetime.now()
    date = now.strftime("%Y-%m-%d")
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT id FROM attendance
        WHERE person_id=? AND date=? AND status='IN_PROGRESS' AND class_key=?
        ORDER BY id DESC LIMIT 1
    """, (person_id, date, class_key))
    row = cur.fetchone()
    if row:
        conn.close()
        return int(row[0])

    cur.execute("SELECT name, role, department FROM people WHERE person_id=?", (person_id,))
    p = cur.fetchone()
    if not p:
        conn.close()
        raise ValueError(f"Unknown person_id: {person_id}")

    name, role, dept = p
    cur.execute("""
        INSERT INTO attendance(
            person_id, name, role, department,
            date, entry_time, exit_time, visible_minutes,
            status, camera_id, subject, class_key,
            liveness_result, spoof_suspected, emotion, behavior_flags
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        person_id, name, role, dept,
        date, now.strftime("%H:%M:%S"), None, 0.0,
        "IN_PROGRESS", camera_id, subject, class_key,
        "NOT_REQUIRED", 0, None, None
    ))
    att_id = cur.lastrowid
    conn.commit()
    conn.close()
    return int(att_id)

def add_visible_minutes(attendance_id, delta_minutes):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE attendance
        SET visible_minutes = COALESCE(visible_minutes,0) + ?
        WHERE id=?
    """, (float(delta_minutes), attendance_id))
    conn.commit()
    conn.close()

def update_live_fields(attendance_id, emotion=None, behavior_flags=None):
    conn = get_connection()
    cur = conn.cursor()
    if emotion is not None:
        cur.execute("UPDATE attendance SET emotion=? WHERE id=?", (emotion, attendance_id))
    if behavior_flags is not None:
        cur.execute("UPDATE attendance SET behavior_flags=? WHERE id=?", (behavior_flags, attendance_id))
    conn.commit()
    conn.close()

def set_liveness(attendance_id, result, spoof_suspected=0, status_override=None):
    conn = get_connection()
    cur = conn.cursor()
    if status_override:
        cur.execute("UPDATE attendance SET liveness_result=?, spoof_suspected=?, status=? WHERE id=?",
                    (result, int(spoof_suspected), status_override, attendance_id))
    else:
        cur.execute("UPDATE attendance SET liveness_result=?, spoof_suspected=? WHERE id=?",
                    (result, int(spoof_suspected), attendance_id))
    conn.commit()
    conn.close()

def log_spoof(person_id, name, camera_id, reason):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO spoof_events(ts, person_id, name, camera_id, reason) VALUES(?,?,?,?,?)",
                (datetime.now().isoformat(timespec="seconds"), person_id, name, camera_id, reason))
    conn.commit()
    conn.close()

def finalize_attendance(attendance_id, visible_minutes, final_status):
    now = datetime.now()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE attendance
        SET exit_time=?, visible_minutes=?, status=?
        WHERE id=?
    """, (now.strftime("%H:%M:%S"), float(round(visible_minutes, 2)), final_status, attendance_id))
    conn.commit()
    conn.close()

def get_visible_minutes(attendance_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(visible_minutes,0) FROM attendance WHERE id=?", (attendance_id,))
    vm = float(cur.fetchone()[0] or 0.0)
    conn.close()
    return vm
