import cv2
import numpy as np
import pytest

from multimedia.frame_enhancement import enhance_blurry_image


def _sharpness(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def test_moderately_blurred_edges_gain_edge_contrast():
    source = np.zeros((240, 320, 3), dtype=np.uint8)
    source[60:180, 80:240] = 255
    blurred = cv2.GaussianBlur(source, (5, 5), 1.2)

    enhanced = enhance_blurry_image(blurred)

    assert not np.array_equal(enhanced, blurred)
    assert _sharpness(enhanced) > _sharpness(blurred)
    assert enhanced.shape == blurred.shape
    assert enhanced.dtype == blurred.dtype


def test_sharp_image_is_returned_unchanged():
    source = np.zeros((240, 320, 3), dtype=np.uint8)
    source[60:180, 80:240] = 255

    result = enhance_blurry_image(source)

    assert result is source


def test_empty_image_is_returned_unchanged():
    empty = np.array([], dtype=np.uint8)
    assert enhance_blurry_image(empty) is empty


def test_invalid_image_shape_is_rejected():
    with pytest.raises(ValueError, match="uint8 BGR"):
        enhance_blurry_image(np.zeros((100, 100), dtype=np.uint8))


def test_invalid_enhancement_parameters_are_rejected():
    image = np.zeros((20, 20, 3), dtype=np.uint8)
    with pytest.raises(ValueError):
        enhance_blurry_image(image, amount=-1)
