"""Best-effort face redaction for EyeSight camera frames.

Frontal and profile Haar cascades are bundled with OpenCV. Detection is still
best-effort: small, distant, occluded, fast-moving, or poorly lit faces may be
missed, so this is not a guarantee of complete anonymization.
"""

from functools import lru_cache

import cv2


@lru_cache(maxsize=1)
def _face_detectors():
    """Load available frontal and profile detectors once per process."""
    cascade_dir = cv2.data.haarcascades
    detector_specs = (
        ("frontal", "haarcascade_frontalface_default.xml"),
        ("profile", "haarcascade_profileface.xml"),
    )
    detectors = []

    for name, filename in detector_specs:
        detector = cv2.CascadeClassifier(cascade_dir + filename)
        if not detector.empty():
            detectors.append((name, detector))

    if not detectors:
        raise RuntimeError("No OpenCV face-detection cascades could be loaded.")

    return tuple(detectors)


def _intersection_over_union(first, second):
    ax, ay, aw, ah = first
    bx, by, bw, bh = second
    left = max(ax, bx)
    top = max(ay, by)
    right = min(ax + aw, bx + bw)
    bottom = min(ay + ah, by + bh)
    intersection = max(0, right - left) * max(0, bottom - top)
    union = aw * ah + bw * bh - intersection
    return intersection / union if union else 0.0


def _detect_faces(gray):
    """Combine frontal and both profile directions, removing duplicate boxes."""
    detections = []
    flipped = cv2.flip(gray, 1)

    for name, detector in _face_detectors():
        search_images = (gray,) if name == "frontal" else (gray, flipped)

        for direction, search_image in enumerate(search_images):
            boxes = detector.detectMultiScale(
                search_image,
                scaleFactor=1.08,
                minNeighbors=4,
                minSize=(18, 18),
            )

            for x, y, width, height in boxes:
                x, y, width, height = map(int, (x, y, width, height))
                if name == "profile" and direction == 1:
                    x = gray.shape[1] - (x + width)
                detections.append((x, y, width, height))

    # Keep the larger box when frontal/profile detectors overlap.
    detections.sort(key=lambda box: box[2] * box[3], reverse=True)
    unique = []
    for candidate in detections:
        if all(_intersection_over_union(candidate, kept) < 0.35 for kept in unique):
            unique.append(candidate)
    return unique


def blur_faces(image):
    """Pixelate and strongly blur each detected face region in a BGR image."""
    if image is None or getattr(image, "size", 0) == 0:
        return image

    height, width = image.shape[:2]
    scale = min(1.0, 800.0 / max(width, 1))
    detection_image = image
    if scale < 1.0:
        detection_image = cv2.resize(
            image,
            (max(1, int(width * scale)), max(1, int(height * scale))),
            interpolation=cv2.INTER_AREA,
        )

    gray = cv2.cvtColor(detection_image, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)

    for x, y, face_width, face_height in _detect_faces(gray):
        if scale < 1.0:
            x = int(x / scale)
            y = int(y / scale)
            face_width = int(face_width / scale)
            face_height = int(face_height / scale)

        margin_x = int(face_width * 0.18)
        margin_y = int(face_height * 0.22)
        x1 = max(0, x - margin_x)
        y1 = max(0, y - margin_y)
        x2 = min(width, x + face_width + margin_x)
        y2 = min(height, y + face_height + margin_y)

        region = image[y1:y2, x1:x2]
        region_height, region_width = region.shape[:2]
        if region_height == 0 or region_width == 0:
            continue

        # Coarse pixelation plus Gaussian blur provides stronger redaction.
        tiny = cv2.resize(
            region,
            (max(1, region_width // 14), max(1, region_height // 14)),
            interpolation=cv2.INTER_AREA,
        )
        pixelated = cv2.resize(
            tiny,
            (region_width, region_height),
            interpolation=cv2.INTER_NEAREST,
        )
        image[y1:y2, x1:x2] = cv2.GaussianBlur(
            pixelated,
            (0, 0),
            sigmaX=max(5.0, min(region_width, region_height) / 5.0),
        )

    return image
