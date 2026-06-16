import csv
from dataclasses import dataclass
from datetime import datetime, time
from typing import List, Optional
from config import TIMETABLE_FILE

@dataclass
class Slot:
    day: str
    start: time
    end: time
    subject: str
    room: str
    camera_id: str
    professor_id: str

    @property
    def class_key(self) -> str:
        return f"{self.day}-{self.start.strftime('%H:%M')}-{self.end.strftime('%H:%M')}-{self.camera_id}-{self.subject}"

def _parse_time(s: str) -> time:
    hh, mm = s.strip().split(":")
    return time(int(hh), int(mm))

def load_timetable() -> List[Slot]:
    slots: List[Slot] = []
    try:
        with open(TIMETABLE_FILE, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                slots.append(Slot(
                    day=r["day"].strip(),
                    start=_parse_time(r["start"]),
                    end=_parse_time(r["end"]),
                    subject=r["subject"].strip(),
                    room=r.get("room","").strip(),
                    camera_id=str(r.get("camera_id","0")).strip(),
                    professor_id=str(r.get("professor_id","")).strip()
                ))
    except FileNotFoundError:
        with open(TIMETABLE_FILE, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["day","start","end","subject","room","camera_id","professor_id"])
            w.writerow(["Mon","10:00","10:50","DBMS","CSE-201","0",""])
        return load_timetable()
    return slots

def get_active_slot(camera_id: str, now: Optional[datetime] = None) -> Optional[Slot]:
    now = now or datetime.now()
    day = now.strftime("%a")
    t = now.time()
    for s in load_timetable():
        if s.day == day and s.camera_id == str(camera_id) and s.start <= t <= s.end:
            return s
    return None
