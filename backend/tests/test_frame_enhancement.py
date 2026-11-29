import cv2
import numpy as np

from multimedia.frame_enhancement import enhance_blurry_image


def test_enhance_blurry_image_preserves_shape_and_dtype():
    checker = (np.indices((128, 128)).sum(axis=0) % 2 * 255).astype(np.uint8)
    sharp = cv2.cvtColor(checker, cv2.COLOR_GRAY2BGR)
    blurry = cv2.GaussianBlur(sharp, (11, 11), 3.0)

    enhanced = enhance_blurry_image(blurry)

    assert enhanced.shape == blurry.shape
    assert enhanced.dtype == np.uint8
    assert not np.array_equal(enhanced, blurry)


def test_enhance_blurry_image_leaves_sharp_frames_unchanged():
    checker = (np.indices((128, 128)).sum(axis=0) % 2 * 255).astype(np.uint8)
    sharp = cv2.cvtColor(checker, cv2.COLOR_GRAY2BGR)

    enhanced = enhance_blurry_image(sharp)

    assert np.array_equal(enhanced, sharp)
