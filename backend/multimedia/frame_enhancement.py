"""Conservative, non-generative sharpening for low-sharpness camera frames."""

import cv2


def enhance_blurry_image(image, min_sharpness: float = 50.0):
    """Apply mild unsharp masking only when a frame scores as potentially blurry.

    This improves edge contrast but cannot reconstruct detail that was never
    captured. The vision model must still treat uncertain text and objects as
    uncertain.
    """
    if image is None or getattr(image, "size", 0) == 0:
        return image

    height, width = image.shape[:2]
    scale = min(1.0, 640.0 / max(height, width))
    sample = image
    if scale < 1.0:
        sample = cv2.resize(
            image,
            (max(1, int(width * scale)), max(1, int(height * scale))),
            interpolation=cv2.INTER_AREA,
        )

    gray = cv2.cvtColor(sample, cv2.COLOR_BGR2GRAY)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if sharpness >= min_sharpness:
        return image

    softened = cv2.GaussianBlur(image, (0, 0), sigmaX=1.0)
    return cv2.addWeighted(image, 1.35, softened, -0.35, 0)
