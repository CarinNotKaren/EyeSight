import cv2
import numpy as np

from multimedia.privacy import blur_faces


def test_empty_and_tiny_frames_are_returned_unchanged():
    assert blur_faces(None) is None
    tiny = np.zeros((20, 20, 3), dtype=np.uint8)
    assert blur_faces(tiny) is tiny


def test_background_without_a_face_is_not_modified(monkeypatch):
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    image[:, :] = (35, 110, 35)
    cv2.line(image, (320, 480), (300, 80), (50, 70, 30), 24)
    for x, y, radius in [(250, 180, 65), (360, 230, 72), (300, 100, 58)]:
        cv2.circle(image, (x, y), radius, (30, 145, 40), -1)
    original = image.copy()

    monkeypatch.setattr("multimedia.privacy._detect_faces", lambda gray: [])
    result = blur_faces(image)

    assert result is image
    assert np.array_equal(result, original)


def test_detected_face_region_is_redacted_without_touching_unrelated_pixels(monkeypatch):
    image = np.full((160, 200, 3), 120, dtype=np.uint8)
    image[40:100, 60:120] = np.arange(60 * 60 * 3, dtype=np.uint8).reshape(60, 60, 3)
    original = image.copy()
    monkeypatch.setattr(
        "multimedia.privacy._detect_faces",
        lambda gray: [(60, 40, 60, 60)],
    )

    result = blur_faces(image)

    assert result is image
    assert not np.array_equal(result[40:100, 60:120], original[40:100, 60:120])
    assert np.array_equal(result[:20, :20], original[:20, :20])
