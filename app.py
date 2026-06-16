import os
from pathlib import Path
import streamlit as st
import pandas as pd
import sqlite3
import csv

from config import DB_NAME, TIMETABLE_FILE
from db import init_db, upsert_person, list_people
from face_encodings_store import build_encodings

st.set_page_config(page_title="Guard Time X Ultimate", layout="wide")
init_db()

st.title("Guard Time X Ultimate")
st.caption("Students + Professors | Timetable | Subject | Liveness | Spoof Logs | Emotion | Behavior Analytics")

page = st.sidebar.radio("Navigation", [
    "Dashboard",
    "Register Person",
    "People",
    "Timetable",
    "Generate Encodings",
    "How to Run"
])

def read_df(q: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query(q, conn)
    conn.close()
    return df

if page == "Register Person":
    st.subheader("Register Student / Professor (Web Portal)")
    with st.form("reg_form"):
        role = st.selectbox("Role", ["student", "professor"])
        name = st.text_input("Full Name")
        person_id = st.text_input("ID (Roll No / Employee ID)")
        department = st.text_input("Department (optional)")
        img = st.file_uploader("Upload a clear face photo (JPG/PNG)", type=["jpg","jpeg","png"])
        submit = st.form_submit_button("Save")

    if submit:
        if not (role and name and person_id and img):
            st.error("Fill Role, Name, ID and upload a photo.")
        else:
            folder = Path("dataset") / ("students" if role=="student" else "professors")
            folder.mkdir(parents=True, exist_ok=True)
            ext = os.path.splitext(img.name)[1].lower() or ".jpg"
            save_path = folder / f"{person_id}{ext}"
            with open(save_path, "wb") as f:
                f.write(img.getbuffer())
            upsert_person(person_id.strip(), name.strip(), role, department.strip(), str(save_path))
            st.success("Saved. Now go to Generate Encodings.")

elif page == "Generate Encodings":
    st.subheader("Generate Face Encodings (1-click)")
    if st.button("Generate / Rebuild Encodings"):
        n = build_encodings()
        if n == 0:
            st.error("No encodings generated. Use a clear, well-lit front face photo.")
        else:
            st.success(f"Encodings generated for {n} people.")

elif page == "People":
    st.subheader("Registered People")
    rows = list_people()
    if not rows:
        st.info("No one registered yet.")
    else:
        st.dataframe(pd.DataFrame(rows, columns=["person_id","name","role","department","image_path"]), use_container_width=True)

elif page == "Timetable":
    st.subheader("Timetable (Automatic Timetable Integration)")
    st.write("Attendance runs only during active slot for each camera_id.")
    if not os.path.exists(TIMETABLE_FILE):
        with open(TIMETABLE_FILE, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["day","start","end","subject","room","camera_id","professor_id"])
            w.writerow(["Mon","10:00","10:50","DBMS","CSE-201","0",""])

    content = Path(TIMETABLE_FILE).read_text(encoding="utf-8")
    new_content = st.text_area("Edit timetable.csv", value=content, height=260)
    if st.button("Save Timetable"):
        Path(TIMETABLE_FILE).write_text(new_content, encoding="utf-8")
        st.success("Saved timetable.")
    st.code(new_content, language="csv")

elif page == "Dashboard":
    st.subheader("University Dashboard")
    att_df = read_df("SELECT * FROM attendance ORDER BY id DESC LIMIT 500")
    spoof_df = read_df("SELECT * FROM spoof_events ORDER BY id DESC LIMIT 200")

    col1, col2, col3, col4 = st.columns(4)
    people_df = read_df("SELECT role, COUNT(*) as count FROM people GROUP BY role")
    total_people = int(people_df["count"].sum()) if not people_df.empty else 0

    with col1: st.metric("Registered People", total_people)
    with col2: st.metric("Attendance Records", int(len(att_df)))
    with col3:
        inprog = read_df("SELECT COUNT(*) as c FROM attendance WHERE status='IN_PROGRESS'")
        st.metric("Live In-Progress", int(inprog["c"].iloc[0]) if not inprog.empty else 0)
    with col4: st.metric("Spoof Attempts", int(len(spoof_df)))

    st.divider()
    st.write("### Latest Attendance")
    st.dataframe(att_df, use_container_width=True)

    if not att_df.empty:
        st.write("### Status Counts")
        st.bar_chart(att_df["status"].value_counts())

        st.write("### Emotion Counts")
        emo = att_df["emotion"].dropna()
        if not emo.empty:
            st.bar_chart(emo.value_counts())

        st.write("### Behavior Flags Counts")
        bf = att_df["behavior_flags"].dropna()
        if not bf.empty:
            counts = {}
            for s in bf:
                for k in str(s).split(","):
                    k = k.strip()
                    if k:
                        counts[k] = counts.get(k, 0) + 1
            if counts:
                st.bar_chart(pd.Series(counts).sort_values(ascending=False))

    st.divider()
    st.write("### Spoof Events")
    st.dataframe(spoof_df, use_container_width=True)

else:
    st.subheader("How to Run")
    st.markdown("""
1) Install:
```bash
pip install -r requirements.txt
```
2) Run portal:
```bash
streamlit run app.py
```
3) Register people + Generate encodings
4) Edit timetable
5) Run server:
```bash
python run_surveillance.py
```
""")
