import os
import cv2
import time
from datetime import datetime
from backend.database import get_db
import logging

logger = logging.getLogger(__name__)

UNKNOWN_FACES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "unknown_faces")
COOLDOWN_SECONDS = 10

class UnknownService:
    def __init__(self):
        self.last_saved_time = 0
        os.makedirs(UNKNOWN_FACES_DIR, exist_ok=True)

    def process_unknown(self, frame, bbox):
        """
        Process an unknown face, saving it to disk and logging in DB if cooldown passed.
        bbox should be in format (x1, y1, x2, y2)
        """
        current_time = time.time()
        
        # Check cooldown to prevent flooding
        if current_time - self.last_saved_time < COOLDOWN_SECONDS:
            return None

        x1, y1, x2, y2 = [int(v) for v in bbox]
        
        # Add some padding for better face context
        h, w = frame.shape[:2]
        padding = 20
        x1 = max(0, x1 - padding)
        y1 = max(0, y1 - padding)
        x2 = min(w, x2 + padding)
        y2 = min(h, y2 + padding)

        cropped_face = frame[y1:y2, x1:x2]
        
        if cropped_face.size == 0:
            return None

        # Generate unique filename
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"unknown_{timestamp_str}.jpg"
        filepath = os.path.join(UNKNOWN_FACES_DIR, filename)

        # Save image
        cv2.imwrite(filepath, cropped_face)

        # Insert into database
        db = get_db()
        try:
            query = "INSERT INTO unknown_visitors (image_path) VALUES (?)"
            db.execute_query(query, (filename,))
            logger.info(f"Saved unknown visitor to {filename}")
        except Exception as e:
            logger.error(f"Failed to save unknown visitor to DB: {e}")

        self.last_saved_time = current_time
        return filename

# Global singleton
unknown_service = UnknownService()

def get_unknown_service():
    return unknown_service
