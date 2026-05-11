from __future__ import annotations

import re

import numpy as np

from src.vision.models import OCRResult


ALBUM_CODE_PATTERN = re.compile(r"\b[A-Z]{2,6}\s*\d{1,3}\b")
FALLBACK_NUMBER_PATTERN = re.compile(r"\b\d{1,4}[A-Z]?\b")


def _extract_candidate(lines: list[str]) -> str:
    for line in lines:
        upper_line = line.upper()
        match = ALBUM_CODE_PATTERN.search(upper_line)
        if match:
            return " ".join(match.group(0).split())
    for line in lines:
        upper_line = line.upper()
        match = FALLBACK_NUMBER_PATTERN.search(upper_line)
        if match:
            return match.group(0)
    return ""


class OCRProvider:
    provider_name = "base"

    def read(self, image: np.ndarray) -> OCRResult:
        raise NotImplementedError


class NullOCRProvider(OCRProvider):
    provider_name = "manual"

    def read(self, image: np.ndarray) -> OCRResult:
        return OCRResult(
            text="",
            candidate_number="",
            confidence=0.0,
            provider_name=self.provider_name,
            raw_lines=[],
        )


class RapidOCROCRProvider(OCRProvider):
    provider_name = "rapidocr"

    def __init__(self) -> None:
        from rapidocr_onnxruntime import RapidOCR

        self.engine = RapidOCR()

    def read(self, image: np.ndarray) -> OCRResult:
        lines: list[str] = []
        confidence = 0.0
        result, _elapsed = self.engine(image)

        if result:
            for item in result:
                if len(item) >= 3:
                    text = str(item[1]).strip()
                    score = float(item[2])
                    if text:
                        lines.append(text)
                        confidence = max(confidence, score)

        text_blob = " | ".join(lines)
        return OCRResult(
            text=text_blob,
            candidate_number=_extract_candidate(lines),
            confidence=confidence,
            provider_name=self.provider_name,
            raw_lines=lines,
        )


def build_default_ocr_provider() -> OCRProvider:
    try:
        return RapidOCROCRProvider()
    except Exception:
        return NullOCRProvider()

