from __future__ import annotations

import threading
from dataclasses import dataclass
from datetime import datetime, timezone

import cv2
import numpy as np
import streamlit as st

from src.config.settings import (
    LIVE_CAPTURE_INTERVAL_SECONDS,
    LIVE_CONFIDENCE_THRESHOLD,
    LIVE_SAME_CODE_COOLDOWN_SECONDS,
    LIVE_STABLE_FRAMES_REQUIRED,
)
from src.core.album_service import AlbumService
from src.core.live_scan import LiveScanController, LiveScanSnapshot
from src.vision.image_io import save_capture_image
from src.vision.pipeline import StickerVisionPipeline

try:
    from streamlit_webrtc import webrtc_streamer
except ImportError:  # pragma: no cover - covered by import validation instead
    webrtc_streamer = None


@dataclass
class FrameSnapshot:
    frame_id: int
    frame_bgr: np.ndarray


class LiveFrameBuffer:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._frame_bgr: np.ndarray | None = None
        self._frame_id = 0

    def update(self, frame_bgr: np.ndarray) -> None:
        with self._lock:
            self._frame_bgr = frame_bgr.copy()
            self._frame_id += 1

    def read(self) -> FrameSnapshot | None:
        with self._lock:
            if self._frame_bgr is None:
                return None
            return FrameSnapshot(frame_id=self._frame_id, frame_bgr=self._frame_bgr.copy())


def _get_frame_buffer() -> LiveFrameBuffer:
    if "live_frame_buffer" not in st.session_state:
        st.session_state["live_frame_buffer"] = LiveFrameBuffer()
    return st.session_state["live_frame_buffer"]


def _get_controller() -> LiveScanController:
    if "live_scan_controller" not in st.session_state:
        st.session_state["live_scan_controller"] = LiveScanController(
            threshold=LIVE_CONFIDENCE_THRESHOLD,
            stable_frames_required=LIVE_STABLE_FRAMES_REQUIRED,
            cooldown_seconds=LIVE_SAME_CODE_COOLDOWN_SECONDS,
        )
    return st.session_state["live_scan_controller"]


def _get_recent_events() -> list[dict[str, str]]:
    return st.session_state.setdefault("live_recent_events", [])


def _append_recent_event(event: dict[str, str]) -> None:
    recent_events = _get_recent_events()
    recent_events.insert(0, event)
    st.session_state["live_recent_events"] = recent_events[:6]


def _save_live_registration(
    album_service: AlbumService,
    controller: LiveScanController,
    number: str,
    frame_rgb: np.ndarray,
    source: str,
) -> dict[str, str | int]:
    sticker = album_service.find_sticker(number)
    if sticker is None:
        raise ValueError(f"Sticker not found in catalog: {number}")

    back_path = save_capture_image(frame_rgb, sticker["number"], "live_back")
    registered = album_service.register_sticker(
        sticker["number"],
        capture_mode="live_back",
        image_back_path=str(back_path),
        source=source,
    )
    controller.mark_registered(sticker["number"])

    event = {
        "number": sticker["number"],
        "name": sticker["name"],
        "team": sticker["team"],
        "count": str(registered["count"]),
        "registered_at": datetime.now(timezone.utc).strftime("%H:%M:%S UTC"),
        "source": source,
    }
    st.session_state["live_last_event"] = event
    _append_recent_event(event)
    return registered


def _render_status_message(snapshot: LiveScanSnapshot) -> None:
    if snapshot.status == "ready":
        st.success(snapshot.message)
    elif snapshot.status in {"manual_review", "unknown", "cooldown"}:
        st.warning(snapshot.message)
    else:
        st.info(snapshot.message)


def _render_recent_events() -> None:
    recent_events = _get_recent_events()
    st.markdown("#### Registros recentes")
    if not recent_events:
        st.caption("Nenhuma figurinha registrada nesta sessao.")
        return
    for event in recent_events:
        st.markdown(
            f"- `{event['number']}` {event['name']} ({event['team']}) "
            f"x{event['count']} via `{event['source']}` as {event['registered_at']}"
        )


@st.fragment(run_every=LIVE_CAPTURE_INTERVAL_SECONDS)
def render_live_status_panel(
    album_service: AlbumService,
    pipeline: StickerVisionPipeline,
    scanner_active: bool,
) -> None:
    controller = _get_controller()
    frame_buffer = _get_frame_buffer()

    if "live_auto_enabled" not in st.session_state:
        st.session_state["live_auto_enabled"] = True
    if "live_manual_number" not in st.session_state:
        st.session_state["live_manual_number"] = ""

    st.toggle(
        "Auto-registrar acima de 0.60",
        key="live_auto_enabled",
        help="Quando ativo, a figurinha entra sozinha apos leitura estavel e confiavel.",
    )

    if not scanner_active:
        controller.reset_tracking()
        st.info("Clique em START para iniciar o scanner ao vivo.")
        st.caption("Dica: use o verso e alinhe a figurinha com boa iluminacao.")
        return

    frame_snapshot = frame_buffer.read()
    if frame_snapshot is None:
        st.info("Aguardando frames da camera.")
        return

    last_processed_frame_id = st.session_state.get("live_last_processed_frame_id")
    if last_processed_frame_id != frame_snapshot.frame_id:
        frame_rgb = cv2.cvtColor(frame_snapshot.frame_bgr, cv2.COLOR_BGR2RGB)
        analysis = pipeline.analyze(frame_rgb)
        sticker = album_service.find_sticker(analysis.candidate_number) if analysis.candidate_number else None
        snapshot = controller.evaluate(
            analysis.candidate_number,
            analysis.confidence,
            catalog_match=sticker is not None,
        )

        st.session_state["live_last_processed_frame_id"] = frame_snapshot.frame_id
        st.session_state["live_last_frame_rgb"] = frame_rgb
        st.session_state["live_analysis_result"] = analysis
        st.session_state["live_snapshot"] = snapshot
        st.session_state["live_catalog_match"] = sticker

        if st.session_state["live_auto_enabled"] and snapshot.should_auto_register and sticker is not None:
            registered = _save_live_registration(
                album_service,
                controller,
                sticker["number"],
                frame_rgb,
                source="live_auto",
            )
            st.session_state["live_snapshot"] = controller.evaluate(
                sticker["number"],
                analysis.confidence,
                catalog_match=True,
            )
            st.toast(
                f"Registrada automaticamente: {registered['number']} x{registered['count']}",
                icon="✅",
            )

    analysis = st.session_state.get("live_analysis_result")
    snapshot = st.session_state.get("live_snapshot")
    sticker = st.session_state.get("live_catalog_match")
    frame_rgb = st.session_state.get("live_last_frame_rgb")

    if analysis is None or snapshot is None:
        st.info("Lendo a figurinha...")
        return

    _render_status_message(snapshot)

    st.markdown("### Scanner guiado")
    st.metric("Codigo sugerido", snapshot.candidate_number or "...")
    st.progress(min(max(snapshot.confidence, 0.0), 1.0), text=f"Confianca {snapshot.confidence:.2f}")

    if sticker:
        st.markdown(
            f"**Match:** `{sticker['number']}` {sticker['name']} ({sticker['team']})"
        )
    else:
        st.markdown("**Match:** aguardando confirmacao")

    if analysis.messages:
        for message in analysis.messages[:2]:
            st.caption(message)

    col1, col2 = st.columns([1, 1])
    with col1:
        st.markdown("#### Recorte atual")
        st.image(analysis.cropped_rgb, use_container_width=True)
    with col2:
        summary = album_service.summary()
        st.markdown("#### Andamento rapido")
        metric_cols = st.columns(2)
        metric_cols[0].metric("Obtidas", int(summary["owned_unique"]))
        metric_cols[1].metric("Repetidas", int(summary["duplicate_copies"]))
        st.metric("Progresso", f'{summary["completion_rate"]:.1f}%')

    st.markdown("#### Confirmacao manual")
    manual_cols = st.columns([1, 1])
    with manual_cols[0]:
        if sticker and frame_rgb is not None and st.button(
            "Registrar sugestao",
            type="primary",
            use_container_width=True,
            key="live_register_suggestion",
        ):
            registered = _save_live_registration(
                album_service,
                controller,
                sticker["number"],
                frame_rgb,
                source="live_manual_suggestion",
            )
            st.success(f"Sugestao registrada: {registered['number']} x{registered['count']}")
    with manual_cols[1]:
        corrected_number = st.text_input(
            "Corrigir codigo",
            key="live_manual_number",
            placeholder=snapshot.candidate_number or "Ex.: BRA 1",
        ).strip()
        if st.button("Salvar codigo corrigido", use_container_width=True, key="live_register_corrected"):
            if frame_rgb is None:
                st.error("Nenhum frame disponivel para registrar.")
            else:
                corrected_sticker = album_service.find_sticker(corrected_number)
                if corrected_sticker is None:
                    st.error("Codigo nao encontrado no catalogo.")
                else:
                    registered = _save_live_registration(
                        album_service,
                        controller,
                        corrected_sticker["number"],
                        frame_rgb,
                        source="live_manual_corrected",
                    )
                    st.success(
                        f"Codigo corrigido registrado: {registered['number']} x{registered['count']}"
                    )

    _render_recent_events()


def render_live_scanner(album_service: AlbumService, pipeline: StickerVisionPipeline) -> None:
    st.subheader("Scanner ao vivo")
    st.caption(
        "Use o verso da figurinha. O app tenta identificar o codigo em tempo real e "
        "registra sozinho quando a leitura fica estavel e confiavel."
    )

    if webrtc_streamer is None:
        st.error(
            "Dependencia `streamlit-webrtc` nao encontrada. Rode `pip install -r requirements.txt`."
        )
        return

    frame_buffer = _get_frame_buffer()

    left_col, right_col = st.columns([1.3, 1.0], gap="large")
    with left_col:
        st.markdown("#### Camera")
        st.caption("Clique em START e alinhe o verso no centro. Evite reflexos.")

        def video_frame_callback(frame):
            frame_bgr = frame.to_ndarray(format="bgr24")
            frame_buffer.update(frame_bgr)
            return frame

        context = webrtc_streamer(
            key="live-sticker-scanner",
            video_frame_callback=video_frame_callback,
            media_stream_constraints={
                "video": {
                    "width": {"ideal": 1280},
                    "height": {"ideal": 720},
                    "facingMode": "environment",
                },
                "audio": False,
            },
            async_processing=True,
        )

        st.caption(
            "Em acesso remoto pelo navegador, camera ao vivo costuma exigir HTTPS."
        )

    with right_col:
        render_live_status_panel(
            album_service=album_service,
            pipeline=pipeline,
            scanner_active=bool(context and context.state.playing),
        )

