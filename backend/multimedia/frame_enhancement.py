"""Conservative edge enhancement for low-sharpness camera frames."""

import cv2
import numpy as np


def enhance_blurry_image(
    image: np.ndarray,
    min_sharpness: float = 50.0,
    amount: float = 1.0,
    sigma: float = 1.0,
    detail_threshold: float = 2.0,
) -> np.ndarray:
    """Apply thresholded unsharp masking to low-sharpness BGR images.

    Enhancement is restricted to luminance detail to avoid amplifying colour
    noise. It increases existing edge contrast; it cannot reconstruct detail
    that the camera did not capture.
    """
    if image is None or getattr(image, "size", 0) == 0:
        return image
    if not isinstance(image, np.ndarray):
        raise TypeError("image must be a NumPy array")
    if image.dtype != np.uint8 or image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("image must be a uint8 BGR image with 3 channels")
    if min_sharpness < 0 or amount < 0 or sigma <= 0 or detail_threshold < 0:
        raise ValueError("thresholds and amount must be non-negative; sigma must be positive")

    height, width = image.shape[:2]
    scale = min(1.0, 640.0 / max(height, width))
    sample = image
    if scale < 1.0:
        sample = cv2.resize(
            image,
            (max(1, round(width * scale)), max(1, round(height * scale))),
            interpolation=cv2.INTER_AREA,
        )

    gray_sample = cv2.cvtColor(sample, cv2.COLOR_BGR2GRAY)
    sharpness = float(cv2.Laplacian(gray_sample, cv2.CV_64F).var())
    if sharpness >= min_sharpness:
        return image

    # Work in YCrCb so sharpening affects luminance, not chroma channels.
    ycrcb = cv2.cvtColor(image, cv2.COLOR_BGR2YCrCb)
    luminance = ycrcb[:, :, 0].astype(np.float32)
    blurred = cv2.GaussianBlur(luminance, (0, 0), sigmaX=sigma)
    detail = luminance - blurred
    detail_mask = (np.abs(detail) >= detail_threshold).astype(np.float32)
    ycrcb[:, :, 0] = np.clip(
        luminance + amount * detail * detail_mask, 0, 255
    ).astype(np.uint8)
    return cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR)
