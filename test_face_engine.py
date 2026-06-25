import cv2

from backend.face_engine import FaceEngine

engine = FaceEngine()

camera = cv2.VideoCapture(0)

while True:

    ret, frame = camera.read()

    results = engine.recognize(frame)

    for result in results:

        x1, y1, x2, y2 = result["bbox"]

        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            (0,255,0),
            2
        )

        cv2.putText(
            frame,
            f'{result["name"]} {result["confidence"]}%',
            (x1, y1-10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0,255,0),
            2
        )

    cv2.imshow(
        "InsightFace Test",
        frame
    )

    if cv2.waitKey(1)==27:
        break

camera.release()
cv2.destroyAllWindows()