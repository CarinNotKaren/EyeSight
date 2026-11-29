"""Best-effort face redaction for EyeSight camera frames.

The detector is OpenCV's bundled frontal-face Haar cascade, so no extra model
download or Python package is required. It will not detect every profile,
small, occluded, or poorly lit face.
"""

from functools import lru_cache

import cv2


@lru_cache(maxsize=1)
def _face_detector():
    cascade_path = (
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    detector = cv2.CascadeClassifier(cascade_path)
    if detector.empty():
        raise RuntimeError("OpenCV's frontal-face cascade could not be loaded.")
    return detector


def blur_faces(image):
    """Blur each face region detected in a BGR image, leaving other pixels intact."""
    if image is None or getattr(image, "size", 0) == 0:
        return image

    detector = _face_detector()
    height, width = image.shape[:2]
    scale = min(1.0, 640.0 / max(width, 1))
    detection_image = image
    if scale < 1.0:
        detection_image = cv2.resize(
            image,
            (max(1, int(width * scale)), max(1, int(height * scale))),
        )

    gray = cv2.cvtColor(detection_image, cv2.COLOR_BGR2GRAY)
    faces = detector.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(24, 24),
    )

    for x, y, face_width, face_height in faces:
        if scale < 1.0:
            x = int(x / scale)
            y = int(y / scale)
            face_width = int(face_width / scale)
            face_height = int(face_height / scale)

        margin_x = int(face_width * 0.12)
        margin_y = int(face_height * 0.12)
        x1 = max(0, x - margin_x)
        y1 = max(0, y - margin_y)
        x2 = min(width, x + face_width + margin_x)
        y2 = min(height, y + face_height + margin_y)

        region = image[y1:y2, x1:x2]
        kernel = max(15, (min(x2 - x1, y2 - y1) // 3) | 1)
        if kernel % 2 == 0:
            kernel += 1
        image[y1:y2, x1:x2] = cv2.GaussianBlur(
            region,
            (kernel, kernel),
            0,
        )

    return image
