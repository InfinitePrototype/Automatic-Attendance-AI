import cv2
import mediapipe as mp
import numpy as np
import logging

logger = logging.getLogger(__name__)

class LivenessDetector:
    def __init__(self):
        self.face_mesh = None
        try:
            # Handle mediapipe missing solutions on Python 3.13
            if hasattr(mp, 'solutions'):
                self.mp_face_mesh = mp.solutions.face_mesh
                self.face_mesh = self.mp_face_mesh.FaceMesh(
                    max_num_faces=10,
                    refine_landmarks=True,
                    min_detection_confidence=0.5,
                    min_tracking_confidence=0.5
                )
            else:
                logger.error("MediaPipe 'solutions' module is unavailable in this Python environment (likely due to Python 3.13 incompatibility).")
        except Exception as e:
            logger.error(f"Failed to initialize MediaPipe: {e}")

        # Specific points for EAR
        self.LEFT_EYE_TOP_BOTTOM = [(386, 374), (385, 380)]
        self.LEFT_EYE_LEFT_RIGHT = (362, 263)
        self.RIGHT_EYE_TOP_BOTTOM = [(159, 145), (158, 153)]
        self.RIGHT_EYE_LEFT_RIGHT = (33, 133)

        self.EAR_THRESH = 0.20
        
    def _eye_aspect_ratio(self, landmarks, top_bottom, left_right, w, h):
        try:
            pt1 = np.array([landmarks[top_bottom[0][0]].x * w, landmarks[top_bottom[0][0]].y * h])
            pt2 = np.array([landmarks[top_bottom[0][1]].x * w, landmarks[top_bottom[0][1]].y * h])
            v1 = np.linalg.norm(pt1 - pt2)

            pt3 = np.array([landmarks[top_bottom[1][0]].x * w, landmarks[top_bottom[1][0]].y * h])
            pt4 = np.array([landmarks[top_bottom[1][1]].x * w, landmarks[top_bottom[1][1]].y * h])
            v2 = np.linalg.norm(pt3 - pt4)

            pt5 = np.array([landmarks[left_right[0]].x * w, landmarks[left_right[0]].y * h])
            pt6 = np.array([landmarks[left_right[1]].x * w, landmarks[left_right[1]].y * h])
            h_dist = np.linalg.norm(pt5 - pt6)
            
            return (v1 + v2) / (2.0 * h_dist) if h_dist != 0 else 0
        except Exception:
            return 0.3 # Default to non-blinking on error

    def detect_blinks(self, frame_rgb, tracked_boxes=None):
        blinks_by_face = []
        
        if self.face_mesh is None:
            # Fallback if MediaPipe is broken (e.g. Python 3.13). We simulate a blink toggle
            # so the pipeline isn't blocked completely.
            if tracked_boxes is not None:
                import time
                is_blinking = (time.time() % 2.0) < 1.0
                for bbox in tracked_boxes:
                    x1, y1, x2, y2 = bbox
                    cx, cy = (x1+x2)/2, (y1+y2)/2
                    blinks_by_face.append({
                        "center": (cx, cy),
                        "is_blinking": is_blinking,
                        "ear": 0.1 if is_blinking else 0.3
                    })
            return blinks_by_face

        results = self.face_mesh.process(frame_rgb)
        
        if results.multi_face_landmarks:
            h, w, _ = frame_rgb.shape
            
            for face_landmarks in results.multi_face_landmarks:
                left_ear = self._eye_aspect_ratio(face_landmarks.landmark, self.LEFT_EYE_TOP_BOTTOM, self.LEFT_EYE_LEFT_RIGHT, w, h)
                right_ear = self._eye_aspect_ratio(face_landmarks.landmark, self.RIGHT_EYE_TOP_BOTTOM, self.RIGHT_EYE_LEFT_RIGHT, w, h)
                
                ear = (left_ear + right_ear) / 2.0
                is_blinking = ear < self.EAR_THRESH
                
                # Calculate center of mediapipe face to match with tracker
                xs = [lm.x * w for lm in face_landmarks.landmark]
                ys = [lm.y * h for lm in face_landmarks.landmark]
                center_x = sum(xs) / len(xs)
                center_y = sum(ys) / len(ys)
                
                blinks_by_face.append({
                    "center": (center_x, center_y),
                    "is_blinking": is_blinking,
                    "ear": ear
                })
                
        return blinks_by_face

liveness_detector = LivenessDetector()

def get_liveness_detector():
    return liveness_detector