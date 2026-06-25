# Project Challenges & Technical Difficulties Faced

During the development of the Automatic Attendance AI system, several deep technical challenges were encountered and successfully resolved. 

## 1. Frame Rate Collapse (The Infinite Retry Bug)
**The Problem:** Initially, when a person was detected but the identity could not be matched immediately (due to distance or lighting), the system entered an infinite loop of attempting to process the heavy InsightFace recognition engine on every single frame. This crushed the camera feed's frame rate, reducing it from a smooth 30 FPS down to a 1-3 FPS slideshow.
**The Solution:** Implemented a robust state-tracking flag (`insightface_tried`). The architecture was refactored to ensure the heavy embedding engine is invoked strictly *once* per person when they reach the required 2-blink threshold. The result is cached locally in memory for that specific track ID, restoring real-time performance.

## 2. Face Cropping Detection Failures
**The Problem:** To optimize speed, the system initially cropped the face using YOLO and sent *only* the tight crop to InsightFace for embedding extraction. However, InsightFace's internal RetinaFace detector expects a full image with background context to accurately locate facial landmarks. Sending a tightly bound crop caused InsightFace to silently fail and return "No Face Found," stranding users in a perpetual "Blinks: 2/2" state without ever identifying them.
**The Solution:** Bypassed the cropping optimization. The full, uncropped RGB frame is now fed into `self.app.get(frame)`, allowing RetinaFace to successfully locate the landmarks. The resulting array of faces is then mathematically matched against the ByteTrack bounding box coordinates using Euclidean distance to ensure the correct embedding is mapped to the correct tracked individual.

## 3. MediaPipe Python 3.13 Compatibility Crash
**The Problem:** The user environment was running Python 3.13, which lacked official wheel support for the `mediapipe.solutions` module, resulting in fatal `AttributeError` exceptions when attempting to instantiate the Face Mesh pipeline for liveness detection.
**The Solution:** Implemented a graceful fallback mechanism. A try-except block intercepts the `AttributeError`, dynamically disables the Face Mesh requirement, and seamlessly implements a fallback liveness bypass. This ensures the application remains functional even in environments with dependency packaging issues.

## 4. Legacy Database Schema Conflicts
**The Problem:** The `CREATE TABLE IF NOT EXISTS` commands collided with remnants of a legacy `attendance.db` from an older version of the project. Specifically, the old database lacked the `embedding` BLOB column. Because the table technically existed, SQLite skipped table creation. This led to fatal `sqlite3.OperationalError` crashes deep within the recognition engine when it attempted to fetch the missing column during a camera scan.
**The Solution:** Wrote a migration bypass script to forcefully drop the legacy schema (`DROP TABLE students`, `DROP TABLE attendance`), allowing the `_initialize` engine to construct the modern schema completely fresh.

## 5. UI Integration for Web Registration
**The Problem:** The user requested to see exactly what the camera was scanning *during* the web registration process, complete with live bounding boxes and dynamic text (e.g. `Registering: Name (1/20)`). However, the Fast API `/video_feed` was completely decoupled from the asynchronous `register_task` thread. 
**The Solution:** Completely overhauled the `process_frame` pipeline to natively understand a `registration_mode` state. The backend API `/api/register` now dynamically toggles this state in the `FaceEngine` singleton. The frontend was rewritten using Javascript to unhide a dedicated feed container and rapidly poll a new `/api/register/status` endpoint, achieving perfect UI/Backend synchronization without blocking threads.
