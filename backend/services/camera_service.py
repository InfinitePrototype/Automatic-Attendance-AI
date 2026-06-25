import cv2
import threading
import time
import logging

logger = logging.getLogger(__name__)

class CameraService:
    def __init__(self, src=0):
        self.src = src
        self.stream = None
        self.grabbed = False
        self.frame = None
        self.stopped = True
        self.thread = None

    def start(self):
        if not self.stopped:
            return
        logger.info(f"Starting camera stream from {self.src}")
        self.stream = cv2.VideoCapture(self.src)
        
        # Optimize resolution for fast inference
        self.stream.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.stream.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        self.grabbed, self.frame = self.stream.read()
        self.stopped = False
        self.thread = threading.Thread(target=self.update, args=())
        self.thread.daemon = True
        self.thread.start()

    def update(self):
        while not self.stopped:
            if self.stream is None or not self.stream.isOpened():
                break
            grabbed, frame = self.stream.read()
            if grabbed:
                self.grabbed = grabbed
                self.frame = frame
            time.sleep(0.01) # Prevent high CPU usage
            
        if self.stream:
            self.stream.release()

    def read(self):
        return self.frame

    def stop(self):
        self.stopped = True
        if self.thread:
            self.thread.join()

# Global singleton
camera_instance = CameraService()

def get_camera():
    return camera_instance