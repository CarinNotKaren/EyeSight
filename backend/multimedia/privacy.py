"""Fast, conservative face redaction for EyeSight camera frames.

The bundled OpenCV frontal-face cascade is intentionally configured to favor
precision over recall. It avoids histogram equalization and profile-cascade
fallbacks, both of which caused false positives on textured backgrounds.
This remains best-effort face privacy, not guaranteed anonymization.
"""

from functools import lru_cache

import cv2


@lru_cache(maxsize=1)
def _face_detector():
    """Load one frontal detector once per backend process."""
    detector = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    if detector.empty():
        raise RuntimeError("The OpenCV frontal face detector could not be loaded.")
    return detector


def _detect_faces(gray):
    """Detect conservative frontal-face candidates at the supplied resolution."""
    boxes = _face_detector().detectMultiScale(
        gray,
        scaleFactor=1.12,
        minNeighbors=8,
        minSize=(32, 32),
        flags=cv2.CASCADE_SCALE_IMAGE,
    )

    accepted = []
    image_height, image_width = gray.shape[:2]
    for x, y, width, height in boxes:
        x, y, width, height = map(int, (x, y, width, height))
        if width < 32 or height < 32:
            continue

        aspect_ratio = width / max(height, 1)
        if not 0.72 <= aspect_ratio <= 1.35:
            continue

        if x < 0 or y < 0 or x + width > image_width or y + height > image_height:
            continue

        accepted.append((x, y, width, height))

    return accepted


def blur_faces(image):
    """Blur detected frontal faces in-place and return the BGR image."""
    if image is None or getattr(image, "size", 0) == 0:
        return image

    height, width = image.shape[:2]
    if height < 32 or width < 32:
        return image

    detection_width = min(width, 640)
    if detection_width != width:
        scale = detection_width / width
        detection_height = max(1, int(height * scale))
        detection_image = cv2.resize(
            image,
            (detection_width, detection_height),
            interpolation=cv2.INTER_AREA,
        )
    else:
        scale = 1.0
        detection_image = image

    gray = cv2.cvtColor(detection_image, cv2.COLOR_BGR2GRAY)
    # Histogram equalization amplified foliage and textured backgrounds into
    # false face detections, so detection uses the original grayscale contrast.
    for x, y, face_width, face_height in _detect_faces(gray):
        if scale != 1.0:
            x = int(x / scale)
            y = int(y / scale)
            face_width = int(face_width / scale)
            face_height = int(face_height / scale)

        margin_x = int(face_width * 0.20)
        margin_y = int(face_height * 0.24)
        x1 = max(0, x - margin_x)
        y1 = max(0, y - margin_y)
        x2 = min(width, x + face_width + margin_x)
        y2 = min(height, y + face_height + margin_y)

        region = image[y1:y2, x1:x2]
        region_height, region_width = region.shape[:2]
        if region_height < 2 or region_width < 2:
            continue

        tiny = cv2.resize(
            region,
            (max(1, region_width // 18), max(1, region_height // 18)),
            interpolation=cv2.INTER_AREA,
        )
        image[y1:y2, x1:x2] = cv2.resize(
            tiny,
            (region_width, region_height),
            interpolation=cv2.INTER_NEAREST,
        )

    return image
