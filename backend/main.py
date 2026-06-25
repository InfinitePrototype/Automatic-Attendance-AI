from fastapi import FastAPI, Request, Form, BackgroundTasks
from fastapi.responses import StreamingResponse, JSONResponse, FileResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from backend.services.camera_service import get_camera
from backend.services.analytics_service import get_analytics_service
from backend.services.report_service import get_report_service
from backend.database import get_db
from backend.face_engine import get_face_engine
from backend.utils.image_utils import encode_frame_to_jpeg
from backend.utils.helpers import serialize_embedding
import os
import cv2
import threading
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

# Setup templates and static files
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
templates = Jinja2Templates(directory=os.path.join(frontend_dir, "templates"))
app.mount("/static", StaticFiles(directory=os.path.join(frontend_dir, "static")), name="static")

# Expose unknown faces for dashboard
app.mount("/unknown_faces", StaticFiles(directory=os.path.join(os.path.dirname(os.path.dirname(__file__)), "unknown_faces")), name="unknown_faces")

camera = get_camera()
analytics = get_analytics_service()
reports = get_report_service()
db = get_db()
engine = get_face_engine()

@app.on_event("startup")
def startup_event():
    camera.start()

@app.on_event("shutdown")
def shutdown_event():
    camera.stop()

def video_stream_generator():
    while True:
        frame = camera.read()
        if frame is not None:
            processed_frame = engine.process_frame(frame)
            jpeg_bytes = encode_frame_to_jpeg(processed_frame)
            if jpeg_bytes:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + jpeg_bytes + b'\r\n')
        else:
            # Fallback frame
            import numpy as np
            blank_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(blank_frame, "Camera Offline/Loading...", (100, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            jpeg_bytes = encode_frame_to_jpeg(blank_frame)
            if jpeg_bytes:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + jpeg_bytes + b'\r\n')
        time.sleep(0.03)

@app.get("/video_feed")
def video_feed():
    return StreamingResponse(video_stream_generator(), media_type="multipart/x-mixed-replace; boundary=frame")

@app.get("/")
def dashboard(request: Request):
    return templates.TemplateResponse(request=request, name="dashboard.html", context={})

@app.get("/analytics")
def analytics_page(request: Request):
    return templates.TemplateResponse(request=request, name="analytics.html", context={})

@app.get("/register")
def register_page(request: Request):
    return templates.TemplateResponse(request=request, name="register.html", context={})

@app.get("/reports")
def reports_page(request: Request):
    return templates.TemplateResponse(request=request, name="reports.html", context={})

@app.get("/api/stats")
def get_stats():
    return analytics.get_dashboard_stats()

@app.get("/api/analytics/weekly")
def get_weekly_analytics():
    return analytics.get_weekly_attendance_data()

@app.get("/api/analytics/student")
def get_student_analytics():
    return analytics.get_attendance_by_student()

@app.get("/api/attendance")
def get_attendance():
    query = """
        SELECT a.date, a.time, s.name 
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        ORDER BY a.date DESC, a.time DESC
        LIMIT 50
    """
    data = db.fetch_all(query)
    return JSONResponse(content=data)

@app.get("/api/unknown")
def get_unknown_visitors():
    query = "SELECT image_path, timestamp FROM unknown_visitors ORDER BY timestamp DESC LIMIT 10"
    data = db.fetch_all(query)
    return JSONResponse(content=data)

@app.get("/api/reports/generate")
def generate_report(format: str = "csv"):
    try:
        filename = reports.generate_report(format)
        return {"message": "Report generated", "filename": filename}
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

@app.post("/api/register")
def register_student(name: str = Form(...)):
    if getattr(engine, 'registration_mode', False):
        return JSONResponse(content={"error": "Registration already in progress"}, status_code=400)
    
    engine.start_registration(name)
    return {"status": "started", "message": f"Capturing 20 frames for {name}"}

@app.get("/api/register/status")
def register_status():
    return {"is_registering": getattr(engine, 'registration_mode', False)}