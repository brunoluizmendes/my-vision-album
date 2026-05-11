from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class OCRResult:
    text: str
    candidate_number: str
    confidence: float
    provider_name: str
    raw_lines: list[str] = field(default_factory=list)


@dataclass
class VisionResult:
    preview_rgb: np.ndarray
    cropped_rgb: np.ndarray
    ocr_text: str
    candidate_number: str
    confidence: float
    provider_name: str
    messages: list[str] = field(default_factory=list)

