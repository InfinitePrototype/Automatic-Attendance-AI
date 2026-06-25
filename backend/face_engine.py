import cv2
import numpy as np
import supervision as sv
from ultralytics import YOLO
import insightface
import time
from backend.database import get_db
from backend.utils.helpers import cosine_similarity, serialize_embedding, deserialize_embedding
from backend.liveness import get_liveness_detector
from backend.services.unknown_service import get_unknown_service
from datetime import datetime
import os
import logging

logger = logging.getLogger(__name__)

class FaceEngine:
    def __init__(self):
        # 1. Initialize YOLO face detection
        try:
            # YOLOv11 or YOLOv8 face model. Standard yolov8n is fallback.
            self.detector = YOLO("yolov8n-face.pt")
        except Exception:
            self.detector = YOLO("yolov8n.pt") # Fallback
            
        # 2. Initialize ByteTrack
        self.tracker = sv.ByteTrack()
        
        # 3. Initialize InsightFace for embeddings
        self.app = insightface.app.FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider'])
        self.app.prepare(ctx_id=0, det_size=(640, 640))
        
        self.liveness = get_liveness_detector()
        self.unknown_service = get_unknown_service()
        self.db = get_db()
        
        # State memory for trackers: {track_id: {"blinks": int, "is_blinking_now": bool, "identity": str, "marked_today": bool}}
        self.track_states = {} 
        self.SIMILARITY_THRESH = 0.45
        
        self.load_registered_faces_on_startup()

    def load_registered_faces_on_startup(self):
        """Automatically load registered_faces directory and encode new faces."""
        faces_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "registered_faces")
        if not os.path.exists(faces_dir):
            os.makedirs(faces_dir, exist_ok=True)
            
        existing_students = self.db.fetch_all("SELECT name FROM students")
        existing_names = set([s["name"] for s in existing_students])
        
        for filename in os.listdir(faces_dir):
            if filename.endswith(('.jpg', '.png', '.jpeg')):
                name = os.path.splitext(filename)[0]
                if name not in existing_names:
                    filepath = os.path.join(faces_dir, filename)
                    img = cv2.imread(filepath)
                    if img is not None:
                        faces = self.app.get(img)
                        if len(faces) > 0:
                            embedding = faces[0].normed_embedding
                            self.db.execute_query(
                                "INSERT INTO students (name, embedding) VALUES (?, ?)",
                                (name, serialize_embedding(embedding))
                            )
                            logger.info(f"Registered new student from file: {name}")

    def start_registration(self, name):
        self.registration_mode = True
        self.registration_name = name
        self.registration_frames = 0
        self.registration_embeddings = []
        self.registration_start_time = time.time()

    def _finish_registration(self, success, frame=None):
        if success and len(self.registration_embeddings) > 0:
            avg_emb = sum(self.registration_embeddings) / len(self.registration_embeddings)
            try:
                self.db.execute_query(
                    "INSERT INTO students (name, embedding) VALUES (?, ?)",
                    (self.registration_name, serialize_embedding(avg_emb))
                )
                logger.info(f"Successfully registered {self.registration_name} to DB")
                if frame is not None:
                    faces_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "registered_faces")
                    os.makedirs(faces_dir, exist_ok=True)
                    cv2.imwrite(os.path.join(faces_dir, f"{self.registration_name}.jpg"), frame)
            except Exception as e:
                logger.error(f"Failed to insert {self.registration_name}: {e}")
        
        self.registration_mode = False
        self.registration_name = ""
        self.registration_frames = 0
        self.registration_embeddings = []

    def process_frame(self, frame):
        """Main pipeline: YOLO -> ByteTrack -> MediaPipe -> InsightFace -> SQLite"""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # 1. YOLO Detection
        results = self.detector(frame, verbose=False, classes=[0])[0] # Class 0 is person/face depending on model
        detections = sv.Detections.from_ultralytics(results)
        
        annotated_frame = frame.copy()

        if getattr(self, 'registration_mode', False):
            if time.time() - self.registration_start_time > 15:
                self._finish_registration(success=False)
            
            if len(detections) > 0:
                areas = [(d[2]-d[0])*(d[3]-d[1]) for d in detections.xyxy]
                largest_idx = int(np.argmax(areas))
                x1, y1, x2, y2 = [int(v) for v in detections.xyxy[largest_idx]]
                
                color = (255, 0, 255) # Purple
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 3)
                label = f"Registering: {self.registration_name} ({self.registration_frames}/20)"
                cv2.putText(annotated_frame, label, (x1, max(0, y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
                
                emb = self.extract_embedding_from_image(frame)
                if emb is not None:
                    self.registration_embeddings.append(emb)
                    self.registration_frames += 1
                
                if self.registration_frames >= 20:
                    self._finish_registration(success=True, frame=frame)
            else:
                cv2.putText(annotated_frame, "No face detected!", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                
            return annotated_frame
        
        # 2. ByteTrack Tracking
        tracked_detections = self.tracker.update_with_detections(detections)
        
        # 3. Liveness (MediaPipe)
        tracked_boxes = []
        if len(tracked_detections) > 0:
            tracked_boxes = tracked_detections.xyxy
        blinks_info = self.liveness.detect_blinks(rgb_frame, tracked_boxes)
        
        annotated_frame = frame.copy()
        
        if len(tracked_detections) > 0:
            bboxes = tracked_detections.xyxy
            track_ids = tracked_detections.tracker_id
            
            for bbox, track_id in zip(bboxes, track_ids):
                x1, y1, x2, y2 = [int(v) for v in bbox]
                
                # Initialize state for new tracks
                if track_id not in self.track_states:
                    self.track_states[track_id] = {
                        "blinks": 0, 
                        "is_blinking_now": False, 
                        "identity": None, 
                        "marked_today": False
                    }
                
                state = self.track_states[track_id]
                
                # Match tracker bbox to mediapipe blink result based on center distance
                tracker_center = ((x1 + x2) / 2, (y1 + y2) / 2)
                matched_blink = None
                min_dist = float('inf')
                
                for b_info in blinks_info:
                    dist = np.linalg.norm(np.array(tracker_center) - np.array(b_info["center"]))
                    if dist < max(x2-x1, y2-y1): # Within bbox size
                        if dist < min_dist:
                            min_dist = dist
                            matched_blink = b_info

                if matched_blink:
                    is_blinking = matched_blink["is_blinking"]
                    if is_blinking and not state["is_blinking_now"]:
                        state["blinks"] += 1
                    state["is_blinking_now"] = is_blinking

                # Visual Feedback
                color = (0, 0, 255) # Red (Liveness fail)
                label = f"ID: {track_id} | Blinks: {state['blinks']}/2"
                
                if state["blinks"] >= 2:
                    color = (0, 255, 255) # Yellow (Processing Recognition)
                    
                    if state["identity"] is None:
                        # Prevent infinite retries which kill FPS. 
                        # We use a state flag 'insightface_tried'
                        if not state.get("insightface_tried", False):
                            state["insightface_tried"] = True
                            
                            # 4. InsightFace Embedding on FULL frame
                            faces = self.app.get(frame)
                            matched_face = None
                            min_dist = float('inf')
                            
                            tracker_center = ((x1 + x2) / 2, (y1 + y2) / 2)
                            
                            for f in faces:
                                fx1, fy1, fx2, fy2 = f.bbox
                                fcx, fcy = (fx1+fx2)/2, (fy1+fy2)/2
                                dist = np.linalg.norm(np.array(tracker_center) - np.array((fcx, fcy)))
                                if dist < min_dist:
                                    min_dist = dist
                                    matched_face = f
                                    
                            if matched_face and min_dist < max(x2-x1, y2-y1):
                                embedding = matched_face.normed_embedding
                                state["identity"] = self._identify_face(embedding)
                                
                                if state["identity"] == "Unknown":
                                    self.unknown_service.process_unknown(frame, bbox)
                            else:
                                # InsightFace failed to detect a face here
                                state["identity"] = "Unknown"
                                self.unknown_service.process_unknown(frame, bbox)
                    
                    if state["identity"] and state["identity"] != "Unknown":
                        color = (0, 255, 0) # Green (Verified)
                        label = f"{state['identity']}"
                        
                        if not state["marked_today"]:
                            self._mark_attendance(state["identity"])
                            state["marked_today"] = True
                            
                    elif state["identity"] == "Unknown":
                        label = "Unknown Visitor"

                # Draw BBox and Label
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 2)
                cv2.putText(annotated_frame, label, (x1, max(0, y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        return annotated_frame

    def _identify_face(self, query_embedding):
        students = self.db.fetch_all("SELECT id, name, embedding FROM students")
        best_match = "Unknown"
        best_sim = -1
        
        for student in students:
            db_emb = deserialize_embedding(student["embedding"])
            sim = cosine_similarity(query_embedding, db_emb)
            if sim > best_sim and sim > self.SIMILARITY_THRESH:
                best_sim = sim
                best_match = student["name"]
                
        return best_match

    def _mark_attendance(self, name):
        student = self.db.fetch_one("SELECT id FROM students WHERE name = ?", (name,))
        if not student:
            return
            
        student_id = student["id"]
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H:%M:%S")
        
        try:
            self.db.execute_query(
                "INSERT INTO attendance (student_id, date, time) VALUES (?, ?, ?)",
                (student_id, date_str, time_str)
            )
            logger.info(f"Attendance marked for {name} at {time_str}")
        except Exception as e:
            # UNIQUE constraint will trigger if already marked today
            pass

    def extract_embedding_from_image(self, image):
        """Used for registration."""
        faces = self.app.get(image)
        if len(faces) > 0:
            return faces[0].normed_embedding
        return None

face_engine = FaceEngine()

def get_face_engine():
    return face_engine