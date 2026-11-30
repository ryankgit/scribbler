"""Load raster images and prepare them for vectorizing."""
from __future__ import annotations

import cv2
import numpy as np
from PIL import Image
from rembg import remove

from scribbler.classes.VectorOptions import VectorOptions

def load_gray(path: str, options: VectorOptions) -> np.ndarray:
    """Load any image as an 8-bit grayscale array (transparency becomes white)."""
    image = Image.open(path)
    if (options.remove_background):
        image = remove(image)
    if image.mode in ("RGBA", "LA") or "transparency" in image.info:
        image = image.convert("RGBA")
        bg = Image.new("RGBA", image.size, (255, 255, 255, 255))
        image = Image.alpha_composite(bg, image)
    gray = np.asarray(image.convert("L"), dtype=np.uint8)
    height, width = gray.shape
    scale = options.max_dim / max(height, width)
    if scale < 1:
        gray = cv2.resize(gray, (max(1, int(width * scale)), max(1, int(height * scale))), interpolation=cv2.INTER_AREA)
    return gray

def blur(gray: np.ndarray, sigma: float) -> np.ndarray:
    if sigma <= 0:
        return gray
    return cv2.GaussianBlur(gray, (0, 0), sigma)
