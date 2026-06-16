import time
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional
import numpy as np
import mediapipe as mp
from config import EYES_CLOSED_SECONDS_SLEEP, EXCESSIVE_MOVE_PX, ANALYTICS_WINDOW_SECONDS

mp_face_mesh = mp.solutions.face_mesh
LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]
MOUTH_LEFT = 61
MOUTH_RIGHT = 291
MOUTH_TOP = 13
MOUTH_BOTTOM = 14

def _ear(pts: np.ndarray) -> float:
    p1,p2,p3,p4,p5,p6 = pts
    return (np.linalg.norm(p2-p6) + np.linalg.norm(p3-p5)) / (2.0*np.linalg.norm(p1-p4) + 1e-6)

def _smile(xy: np.ndarray) -> float:
    width = np.linalg.norm(xy[MOUTH_LEFT]-xy[MOUTH_RIGHT])
    open_ = np.linalg.norm(xy[MOUTH_TOP]-xy[MOUTH_BOTTOM])
    return float(open_ / (width + 1e-6))

@dataclass
class PersonAnalytics:
    eyes_closed_since: Optional[float] = None
    last_center: Optional[Tuple[float,float]] = None
    movement_score: float = 0.0
    last_emit: float = field(default_factory=lambda: 0.0)

class BehaviorAnalyzer:
    def __init__(self):
        self.mesh = mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        self.state: Dict[str, PersonAnalytics] = {}

    def update(self, person_id: str, rgb_frame, bbox_center: Tuple[float,float]):
        s = self.state.setdefault(person_id, PersonAnalytics())
        now = time.time()
        flags: List[str] = []
        emotion = "unknown"

        res = self.mesh.process(rgb_frame)
        if res.multi_face_landmarks:
            lm = res.multi_face_landmarks[0].landmark
            xy = np.array([[p.x, p.y] for p in lm], dtype=np.float32)

            smile = _smile(xy)
            emotion = "happy" if smile > 0.08 else "neutral"

            ear = (_ear(xy[LEFT_EYE]) + _ear(xy[RIGHT_EYE]))/2.0
            if ear < 0.18:
                if s.eyes_closed_since is None:
                    s.eyes_closed_since = now
            else:
                s.eyes_closed_since = None

            if s.eyes_closed_since and (now - s.eyes_closed_since) > EYES_CLOSED_SECONDS_SLEEP:
                flags.append("sleeping")

        if s.last_center is not None:
            dx = bbox_center[0] - s.last_center[0]
            dy = bbox_center[1] - s.last_center[1]
            dist = (dx*dx + dy*dy) ** 0.5
            if dist > EXCESSIVE_MOVE_PX:
                s.movement_score += 1.0
        s.last_center = bbox_center

        if now - s.last_emit > ANALYTICS_WINDOW_SECONDS:
            if s.movement_score >= 3:
                flags.append("excessive_movement")
            s.movement_score = 0.0
            s.last_emit = now

        return emotion, flags
