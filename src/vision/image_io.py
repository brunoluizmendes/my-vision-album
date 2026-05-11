from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from src.config.settings import IMAGES_DIR


def upload_to_ndarray(uploaded_file) -> np.ndarray:
    image = Image.open(BytesIO(uploaded_file.getvalue())).convert("RGB")
    return np.array(image)


def save_capture_image(image: np.ndarray, number_hint: str, suffix: str) -> Path:
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    safe_number = "_".join(number_hint.strip().lower().split()) or "unknown"
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
    output_path = IMAGES_DIR / f"{safe_number}_{suffix}_{timestamp}.jpg"
    bgr = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    cv2.imwrite(str(output_path), bgr)
    return output_path


def image_to_bytes(image: np.ndarray) -> bytes:
    rgb_image = Image.fromarray(image.astype("uint8"), "RGB")
    buffer = BytesIO()
    rgb_image.save(buffer, format="PNG")
    return buffer.getvalue()
