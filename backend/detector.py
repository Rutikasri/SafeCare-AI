import cv2
import mediapipe as mp
import time
import uuid

mp_pose = mp.solutions.pose

class EventStore:
    def __init__(self):
        self.events = []

    def add_event(self, event_type, room="Room 101", confidence=0.9):
        event = {
            "id": str(uuid.uuid4()),
            "type": event_type,
            "room": room,
            "confidence": confidence,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "status": "active"
        }
        self.events.append(event)

    def list_events(self):
        return self.events

    def acknowledge(self, event_id):
        for e in self.events:
            if e["id"] == event_id:
                e["status"] = "acknowledged"
                break

event_store = EventStore()

class VideoProcessor:
    def __init__(self, camera_index=0):
        self.cap = cv2.VideoCapture(camera_index)
        self.pose = mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.last_height = None
        self.last_state = "unknown"
        self.last_state_time = time.time()
        self.bed_zone = (0.25, 0.2, 0.75, 0.8)
        self.last_in_bed = True

    def process_frame(self):
        ok, frame = self.cap.read()
        if not ok:
            return None, None

        h, w, _ = frame.shape
        blurred = cv2.GaussianBlur(frame, (15, 15), 0)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.pose.process(rgb)

        center_y_norm = None
        person_present = False

        if results.pose_landmarks:
            person_present = True
            landmarks = results.pose_landmarks.landmark
            hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            ankle = landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value]

            center_y_norm = (hip.y + shoulder.y) / 2.0
            vertical_span = abs(shoulder.y - ankle.y)

            current_state = "standing"
            if vertical_span < 0.25:
                current_state = "lying"

            now = time.time()
            if self.last_state == "standing" and current_state == "lying":
                if now - self.last_state_time < 1.0:
                    event_store.add_event("fall", confidence=0.92)
            self.last_state = current_state
            self.last_state_time = now

            cx_norm = hip.x
            cy_norm = hip.y

            x1n, y1n, x2n, y2n = self.bed_zone
            in_bed = x1n <= cx_norm <= x2n and y1n <= cy_norm <= y2n

            if self.last_in_bed and not in_bed:
                event_store.add_event("wandering", confidence=0.85)
            self.last_in_bed = in_bed

            mp_drawing = mp.solutions.drawing_utils
            mp_drawing.draw_landmarks(
                blurred,
                results.pose_landmarks,
                mp_pose.POSE_CONNECTIONS,
            )

        x1n, y1n, x2n, y2n = self.bed_zone
        x1, y1 = int(x1n * w), int(y1n * h)
        x2, y2 = int(x2n * w), int(y2n * h)
        cv2.rectangle(blurred, (x1, y1), (x2, y2), (255, 255, 255), 2)

        ret, jpeg = cv2.imencode(".jpg", blurred)
        if not ret:
            return None, None

        return jpeg.tobytes(), center_y_norm
