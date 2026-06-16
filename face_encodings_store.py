import os, pickle
from pathlib import Path
import face_recognition
from config import ENCODINGS_FILE
from db import list_people

def build_encodings():
    encodings, labels = [], []
    for person_id, name, role, dept, image_path in list_people():
        if not image_path or not os.path.exists(image_path):
            continue
        img = face_recognition.load_image_file(image_path)
        enc = face_recognition.face_encodings(img)
        if not enc:
            continue
        encodings.append(enc[0])
        labels.append(f"{name}|{person_id}|{role}|{dept or ''}")
    Path(os.path.dirname(ENCODINGS_FILE)).mkdir(parents=True, exist_ok=True)
    with open(ENCODINGS_FILE, "wb") as f:
        pickle.dump({"encodings": encodings, "labels": labels}, f)
    return len(encodings)

def load_encodings():
    if not os.path.exists(ENCODINGS_FILE):
        return [], []
    with open(ENCODINGS_FILE, "rb") as f:
        data = pickle.load(f)
    return data.get("encodings", []), data.get("labels", [])
