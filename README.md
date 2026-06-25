# Automatic Attendance AI

Welcome to **Automatic Attendance AI**, a high-performance, production-ready AI facial recognition attendance system.

## 🌟 Key Features

*   **Real-Time Facial Recognition**: Utilizes InsightFace (`w600k_r50.onnx`) for state-of-the-art embedding extraction and identity verification.
*   **Robust Face Tracking**: Implements ByteTrack for blazing-fast multi-object tracking to ensure identities persist stably across frames.
*   **Anti-Spoofing & Liveness Detection**: Integrates MediaPipe Face Mesh to enforce a 2-blink verification system, preventing spoofing via photographs or screens.
*   **Asynchronous Dashboard**: Beautiful Glassmorphism frontend running on FastAPI, featuring real-time attendance polling, unknown visitor logs, and graphical statistics.
*   **Concurrent SQLite Database**: Thread-safe WAL-enabled SQLite database for zero-latency operations during tracking.
*   **Automated Registration**: Smooth, UI-integrated workflow that captures 20 frames automatically, averages the embedding, and dynamically stores new users directly from the web panel. Drop-in folder registration is also natively supported.
*   **Automated Reports**: Generates attendance history in CSV, Excel, and PDF formats instantly.

## 🛠️ Technology Stack

*   **Backend**: Python 3.13, FastAPI, Uvicorn
*   **Computer Vision**: OpenCV, Ultralytics YOLOv8, Supervision (ByteTrack)
*   **AI Models**: InsightFace (buffalo_l ONNX runtime)
*   **Frontend**: HTML5, Vanilla CSS (Glassmorphism), Vanilla JS, Chart.js
*   **Database**: SQLite3 (WAL Mode)

## 🚀 Installation & Setup

1.  **Clone the Repository**
    ```bash
    git clone https://github.com/YOUR_USERNAME/Automatic-Attendance-AI.git
    cd Automatic-Attendance-AI
    ```

2.  **Install Dependencies**
    Ensure you have Python 3.13+ installed.
    ```bash
    pip install -r requirements.txt
    ```

3.  **Run the Server**
    ```bash
    python run.py
    ```

4.  **Access the Dashboard**
    Open your web browser and navigate to: `http://localhost:8000`

## 📂 Project Structure

```
Automatic-Attendance-AI/
├── backend/
│   ├── database.py         # SQLite connection & schema
│   ├── face_engine.py      # Core AI pipeline (YOLO -> ByteTrack -> InsightFace)
│   ├── liveness.py         # MediaPipe blink detection
│   ├── main.py             # FastAPI routing and endpoints
│   ├── services/           # Analytics, Reports, Camera
│   └── utils/              # Embedding math and image encoders
├── frontend/
│   ├── static/             # CSS & JS assets
│   └── templates/          # Jinja2 HTML views
├── database/               # Local SQLite storage
├── registered_faces/       # Drop-in image registration
├── reports/                # Generated attendance sheets
└── unknown_faces/          # Stored anomalies
```

## 📜 License

This project is open-source and available under the MIT License.
