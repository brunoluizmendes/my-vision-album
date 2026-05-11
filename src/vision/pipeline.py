from __future__ import annotations

import cv2
import numpy as np

from src.config.settings import LIVE_CONFIDENCE_THRESHOLD
from src.vision.detector import detect_and_crop, preprocess_for_ocr
from src.vision.models import VisionResult
from src.vision.ocr import build_default_ocr_provider


class StickerVisionPipeline:
    def __init__(self) -> None:
        self.ocr_provider = build_default_ocr_provider()

    def analyze(self, image: np.ndarray) -> VisionResult:
        cropped, detection_score, messages = detect_and_crop(image)
        prepared = preprocess_for_ocr(cropped)
        ocr_result = self.ocr_provider.read(prepared)

        combined_confidence = round((detection_score + ocr_result.confidence) / 2.0, 2)
        if not ocr_result.candidate_number:
            messages.append("OCR sem sugestao confiavel. Confirme manualmente o codigo.")
        elif combined_confidence < LIVE_CONFIDENCE_THRESHOLD:
            messages.append("Sugestao com baixa confianca. Confirme antes de salvar.")

        cropped_rgb = cropped if cropped.ndim == 3 else cv2.cvtColor(cropped, cv2.COLOR_GRAY2RGB)

        return VisionResult(
            preview_rgb=image,
            cropped_rgb=cropped_rgb,
            ocr_text=ocr_result.text,
            candidate_number=ocr_result.candidate_number,
            confidence=combined_confidence,
            provider_name=ocr_result.provider_name,
            messages=messages,
        )
