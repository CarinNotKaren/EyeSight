import cv2
import numpy as np

from multimedia.frame_enhancement import enhance_blurry_image


def _rectangle_frame():
    gray = np.zeros((128, 128), dtype=np.uint8)
    gray[30:98, 30:98] = 180
    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)


def test_enhance_blurry_image_preserves_shape_and_dtype():
    sharp = _rectangle_frame()
    blurry = cv2.GaussianBlur(sharp, (0, 0), sigmaX=4.0)

    enhanced = enhance_blurry_image(blurry)

    assert enhanced.shape == blurry.shape
    assert enhanced.dtype == np.uint8
    assert not np.array_equal(enhanced, blurry)


def test_enhance_blurry_image_leaves_sharp_frames_unchanged():
    sharp = _rectangle_frame()

    enhanced = enhance_blurry_image(sharp)

    assert np.array_equal(enhanced, sharp)
