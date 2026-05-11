from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from src.catalog.repository import CatalogRepository


@dataclass
class LiveScanSnapshot:
    candidate_number: str
    confidence: float
    stable_frames: int
    status: str
    message: str
    should_auto_register: bool
    cooldown_seconds_remaining: float = 0.0


class LiveScanController:
    def __init__(
        self,
        threshold: float = 0.60,
        stable_frames_required: int = 3,
        cooldown_seconds: float = 3.0,
    ) -> None:
        self.threshold = threshold
        self.stable_frames_required = stable_frames_required
        self.cooldown_seconds = cooldown_seconds
        self._current_candidate = ""
        self._stable_frames = 0
        self._last_registered_number = ""
        self._last_registered_at: datetime | None = None

    def reset_tracking(self) -> None:
        self._current_candidate = ""
        self._stable_frames = 0

    def mark_registered(self, number: str, now: datetime | None = None) -> None:
        current_time = now or datetime.now(timezone.utc)
        normalized = CatalogRepository.normalize_number(number)
        self._last_registered_number = normalized
        self._last_registered_at = current_time
        self._current_candidate = normalized
        self._stable_frames = 0

    def evaluate(
        self,
        candidate_number: str,
        confidence: float,
        catalog_match: bool,
        now: datetime | None = None,
    ) -> LiveScanSnapshot:
        current_time = now or datetime.now(timezone.utc)
        normalized = CatalogRepository.normalize_number(candidate_number) if candidate_number else ""

        if not normalized:
            self.reset_tracking()
            return LiveScanSnapshot(
                candidate_number="",
                confidence=confidence,
                stable_frames=0,
                status="waiting",
                message="Posicione o verso da figurinha na frente da camera.",
                should_auto_register=False,
            )

        if normalized == self._current_candidate:
            self._stable_frames += 1
        else:
            self._current_candidate = normalized
            self._stable_frames = 1

        if not catalog_match:
            return LiveScanSnapshot(
                candidate_number=normalized,
                confidence=confidence,
                stable_frames=self._stable_frames,
                status="unknown",
                message="Codigo lido, mas ainda nao encontrado no catalogo.",
                should_auto_register=False,
            )

        if confidence < self.threshold:
            return LiveScanSnapshot(
                candidate_number=normalized,
                confidence=confidence,
                stable_frames=self._stable_frames,
                status="manual_review",
                message="Confianca baixa. Revise o codigo antes de registrar.",
                should_auto_register=False,
            )

        cooldown_remaining = self._cooldown_remaining(normalized, current_time)
        if cooldown_remaining > 0:
            return LiveScanSnapshot(
                candidate_number=normalized,
                confidence=confidence,
                stable_frames=self._stable_frames,
                status="cooldown",
                message=f"Aguardando {cooldown_remaining:.1f}s para registrar esse mesmo codigo novamente.",
                should_auto_register=False,
                cooldown_seconds_remaining=cooldown_remaining,
            )

        if self._stable_frames < self.stable_frames_required:
            return LiveScanSnapshot(
                candidate_number=normalized,
                confidence=confidence,
                stable_frames=self._stable_frames,
                status="stabilizing",
                message=(
                    "Segure firme por mais alguns instantes para auto-registro "
                    f"({self._stable_frames}/{self.stable_frames_required})."
                ),
                should_auto_register=False,
            )

        return LiveScanSnapshot(
            candidate_number=normalized,
            confidence=confidence,
            stable_frames=self._stable_frames,
            status="ready",
            message="Confianca suficiente. Registrando automaticamente.",
            should_auto_register=True,
        )

    def _cooldown_remaining(self, normalized: str, now: datetime) -> float:
        if not self._last_registered_at or self._last_registered_number != normalized:
            return 0.0
        elapsed = now - self._last_registered_at
        remaining = timedelta(seconds=self.cooldown_seconds) - elapsed
        return max(remaining.total_seconds(), 0.0)

