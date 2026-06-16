import time
from dataclasses import dataclass
from typing import Dict, Tuple
import numpy as np
import mediapipe as mp

mp_face_mesh = mp.solutions.face_mesh

LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]
NOSE_TIP = 1
LEFT_CHEEK = 234
RIGHT_CHEEK = 454

def _ear(pts: np.ndarray) -> float:
    p1,p2,p3,p4,p5,p6 = pts
    return (np.linalg.norm(p2-p6) + np.linalg.norm(p3-p5)) / (2.0*np.linalg.norm(p1-p4) + 1e-6)

def _yaw_proxy(xy: np.ndarray) -> float:
    nose = xy[NOSE_TIP]
    mid = (xy[LEFT_CHEEK] + xy[RIGHT_CHEEK]) / 2.0
    return float((nose[0] - mid[0]) * 180.0)

@dataclass
class Challenge:
    kind: str
    start_ts: float
    passed: bool = False

class LivenessChecker:
    def __init__(self):
        self.mesh = mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        self.state: Dict[str, Challenge] = {}
        self.prev_ear: Dict[str, float] = {}

    def get_or_create(self, person_id: str) -> Challenge:
        ch = self.state.get(person_id)
        if ch is None or (time.time() - ch.start_ts) > 30:
            kind = np.random.choice(["BLINK","TURN_LEFT","TURN_RIGHT"])
            ch = Challenge(kind=kind, start_ts=time.time(), passed=False)
            self.state[person_id] = ch
        return ch

    def evaluate(self, person_id: str, rgb_frame) -> Tuple[bool, str]:
        ch = self.get_or_create(person_id)
        res = self.mesh.process(rgb_frame)
        if not res.multi_face_landmarks:
            return False, ch.kind

        lm = res.multi_face_landmarks[0].landmark
        xy = np.array([[p.x, p.y] for p in lm], dtype=np.float32)

        ear = (_ear(xy[LEFT_EYE]) + _ear(xy[RIGHT_EYE])) / 2.0
        prev = self.prev_ear.get(person_id, ear)
        self.prev_ear[person_id] = ear
        yaw = _yaw_proxy(xy)

        if ch.kind == "BLINK":
            if prev > 0.23 and ear < 0.18:
                ch.passed = True
        elif ch.kind == "TURN_LEFT":
            if yaw < -10:
                ch.passed = True
        elif ch.kind == "TURN_RIGHT":
            if yaw > 10:
                ch.passed = True

        return ch.passed, ch.kind
