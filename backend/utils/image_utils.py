import cv2
import numpy as np

def resize_frame(frame, max_width=640):
    """Resize frame while maintaining aspect ratio to improve inference speed."""
    h, w = frame.shape[:2]
    if w <= max_width:
        return frame
    
    ratio = max_width / float(w)
    new_h = int(h * ratio)
    return cv2.resize(frame, (max_width, new_h))

def encode_frame_to_jpeg(frame):
    """Encode OpenCV frame to JPEG bytes for streaming."""
    ret, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
    if not ret:
        return None
    return buffer.tobytes()
