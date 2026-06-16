import time
import cv2
import numpy as np
import face_recognition
import sqlite3

from config import (
    CAMERA_SOURCES, LOST_TIMEOUT_SECONDS, MIN_ATTENDANCE_MINUTES,
    LIVENESS_REQUIRED, LIVENESS_TIMEOUT_SECONDS, DB_NAME
)
from timetable import get_active_slot
from face_encodings_store import load_encodings
from db import (
    init_db, insert_or_get_inprogress, add_visible_minutes,
    finalize_attendance, get_visible_minutes, set_liveness, log_spoof, update_live_fields
)
from liveness import LivenessChecker
from analytics import BehaviorAnalyzer

def main():
    init_db()
    known_encodings, known_labels = load_encodings()
    if not known_encodings:
        print("No encodings found. Register people in web portal and click 'Generate Encodings'.")
        return

    caps = [cv2.VideoCapture(src) for src in CAMERA_SOURCES]
    sessions = {}
    liveness = LivenessChecker() if LIVENESS_REQUIRED else None
    behavior = BehaviorAnalyzer()
    last_frame_ts = time.time()

    print("Press 'q' to quit surveillance...")

    while True:
        now_ts = time.time()
        dt = max(0.0, now_ts - last_frame_ts)
        last_frame_ts = now_ts

        any_frame = False

        for cam_idx, cap in enumerate(caps):
            ret, frame = cap.read()
            if not ret:
                continue
            any_frame = True

            slot = get_active_slot(camera_id=str(cam_idx))
            if slot is None:
                cv2.putText(frame, "No active class (timetable)", (20,30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,255), 2)
                cv2.imshow(f"Guard Time X - Camera {cam_idx}", frame)
                continue

            subject = slot.subject
            class_key = slot.class_key

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            small = cv2.resize(rgb, (0,0), fx=0.5, fy=0.5)

            locs = face_recognition.face_locations(small)
            encs = face_recognition.face_encodings(small, locs)

            for enc, loc in zip(encs, locs):
                matches = face_recognition.compare_faces(known_encodings, enc, tolerance=0.5)
                if not any(matches):
                    continue
                dists = face_recognition.face_distance(known_encodings, enc)
                best = int(np.argmin(dists))
                if not matches[best]:
                    continue

                label = known_labels[best]
                parts = label.split("|")
                name = parts[0]
                person_id = parts[1]
                role = parts[2] if len(parts)>2 else ""

                att_id = insert_or_get_inprogress(person_id, str(cam_idx), subject, class_key)

                if LIVENESS_REQUIRED:
                    sess = sessions.get(person_id)
                    if sess is None:
                        sessions[person_id] = {
                            "last_seen": now_ts,
                            "attendance_id": att_id,
                            "liveness_start": now_ts,
                            "liveness_passed": False,
                            "name": name
                        }
                        sess = sessions[person_id]
                    else:
                        sess["last_seen"] = now_ts
                        sess["attendance_id"] = att_id

                    if not sess["liveness_passed"]:
                        passed, required = liveness.evaluate(person_id, rgb)
                        if passed:
                            sess["liveness_passed"] = True
                            set_liveness(att_id, "PASS", 0)
                        else:
                            cv2.putText(frame, f"LIVENESS: {required}", (20,60),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,255), 2)
                            if (now_ts - sess["liveness_start"]) > LIVENESS_TIMEOUT_SECONDS:
                                set_liveness(att_id, "FAIL", 1, status_override="SPOOF_BLOCKED")
                                log_spoof(person_id, name, str(cam_idx), "Liveness not passed (possible phone/photo)")
                                continue
                            continue

                add_visible_minutes(att_id, dt/60.0)

                top, right, bottom, left = loc
                top2, right2, bottom2, left2 = [int(v*2) for v in (top,right,bottom,left)]
                center = ((left2+right2)/2.0, (top2+bottom2)/2.0)

                emotion, flags = behavior.update(person_id, rgb, center)
                if emotion != "unknown" or flags:
                    update_live_fields(att_id, emotion=(emotion if emotion!="unknown" else None),
                                       behavior_flags=(",".join(flags) if flags else None))

                cv2.rectangle(frame, (left2, top2), (right2, bottom2), (0,255,0), 2)
                tag = f"{name} ({role}) | {subject}"
                if flags:
                    tag += " | " + ",".join(flags)
                cv2.putText(frame, tag, (left2, max(20, top2-10)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0), 2)

            cv2.imshow(f"Guard Time X - Camera {cam_idx}", frame)

        to_finalize = [pid for pid, s in sessions.items() if now_ts - s["last_seen"] > LOST_TIMEOUT_SECONDS]
        for pid in to_finalize:
            att_id = sessions[pid]["attendance_id"]
            vm = get_visible_minutes(att_id)

            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            cur.execute("SELECT status FROM attendance WHERE id=?", (att_id,))
            status_now = (cur.fetchone() or ["IN_PROGRESS"])[0]
            conn.close()

            if status_now == "SPOOF_BLOCKED":
                finalize_attendance(att_id, vm, "SPOOF_BLOCKED")
            else:
                final_status = "PRESENT" if vm >= MIN_ATTENDANCE_MINUTES else "SHORT"
                finalize_attendance(att_id, vm, final_status)
            sessions.pop(pid, None)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
        if not any_frame:
            time.sleep(0.05)

    for cap in caps:
        cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
