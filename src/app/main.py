from __future__ import annotations

from pathlib import Path

import streamlit as st

from src.app.live_scanner import render_live_scanner
from src.catalog.repository import CatalogRepository
from src.config.settings import (
    DEFAULT_ALBUM_NAME,
    DEFAULT_CATALOG_PATH,
    DEFAULT_COLLECTION_PATH,
    DEFAULT_EXPORT_XLSX_PATH,
    DEFAULT_SHARE_HTML_PATH,
    DEFAULT_SHARE_JSON_PATH,
    DEFAULT_TRADE_BOARD_PATH,
    EXPORTS_DIR,
)
from src.core.album_service import AlbumService
from src.sharing.trade_board import TradeBoardBuilder
from src.storage.collection_store import CollectionStore
from src.storage.exporters import ExportService
from src.vision.image_io import save_capture_image, upload_to_ndarray
from src.vision.pipeline import StickerVisionPipeline


def _render_capture_input(source_prefix: str, source_type: str):
    if source_type == "Camera":
        return st.camera_input(
            f"{source_prefix}: capture pela camera",
            key=f"{source_prefix}_camera",
        )
    return st.file_uploader(
        f"{source_prefix}: envie uma imagem",
        type=["png", "jpg", "jpeg"],
        key=f"{source_prefix}_upload",
    )


def _safe_display_path(path: Path) -> str:
    return str(path.resolve())


@st.cache_resource(show_spinner=False)
def _prepare_services():
    catalog_repo = CatalogRepository(DEFAULT_CATALOG_PATH)
    collection_store = CollectionStore(DEFAULT_COLLECTION_PATH)
    album_service = AlbumService(catalog_repo, collection_store)
    trade_builder = TradeBoardBuilder()
    export_service = ExportService()
    pipeline = StickerVisionPipeline()
    return catalog_repo, collection_store, album_service, trade_builder, export_service, pipeline


def _render_metrics(summary: dict[str, float | int]) -> None:
    cols = st.columns(5)
    cols[0].metric("Total no album", int(summary["total_stickers"]))
    cols[1].metric("Obtidas", int(summary["owned_unique"]))
    cols[2].metric("Faltantes", int(summary["missing_total"]))
    cols[3].metric("Repetidas", int(summary["duplicate_copies"]))
    cols[4].metric("Progresso", f'{summary["completion_rate"]:.1f}%')


def _render_capture_manual_tab(album_service: AlbumService, pipeline: StickerVisionPipeline) -> None:
    st.subheader("Foto unica ou upload")
    st.caption("Fluxo assistido para quando voce quiser confirmar a leitura antes de salvar.")

    source_type = st.radio("Fonte da imagem", ["Camera", "Upload"], horizontal=True)
    capture_mode = st.radio(
        "Tipo de captura",
        ["Verso", "Frente", "Frente + Verso"],
        horizontal=True,
    )

    front_file = None
    back_file = None

    if capture_mode == "Verso":
        back_file = _render_capture_input("Verso", source_type)
    elif capture_mode == "Frente":
        front_file = _render_capture_input("Frente", source_type)
    else:
        col1, col2 = st.columns(2)
        with col1:
            front_file = _render_capture_input("Frente", source_type)
        with col2:
            back_file = _render_capture_input("Verso", source_type)

    analysis_result = None
    preview_source = back_file or front_file
    preview_label = "verso" if back_file else "frente"

    if preview_source is not None:
        image = upload_to_ndarray(preview_source)
        analysis_result = pipeline.analyze(image)

        col1, col2 = st.columns(2)
        with col1:
            st.image(analysis_result.preview_rgb, caption=f"Imagem analisada ({preview_label})")
        with col2:
            st.image(analysis_result.cropped_rgb, caption="Recorte detectado")

        st.write(f"**OCR:** {analysis_result.ocr_text or 'Nenhum texto identificado.'}")
        st.write(f"**Sugestao:** {analysis_result.candidate_number or 'Sem sugestao'}")
        st.write(f"**Confianca combinada:** {analysis_result.confidence:.2f}")

        if analysis_result.messages:
            for message in analysis_result.messages:
                st.info(message)

    default_number = analysis_result.candidate_number if analysis_result else ""
    number = st.text_input("Numero/codigo da figurinha", value=default_number).strip()

    sticker = album_service.find_sticker(number) if number else None
    if number and sticker is not None:
        st.success(
            f"Figurinha encontrada: {sticker['number']} - {sticker['name']} ({sticker['team']})"
        )
    elif number:
        st.warning("Codigo nao encontrado no catalogo atual.")

    save_clicked = st.button("Registrar figurinha", type="primary")
    if save_clicked:
        if not number:
            st.error("Informe ou confirme o codigo da figurinha antes de registrar.")
            return
        if sticker is None:
            st.error("O codigo informado nao existe no catalogo seed atual.")
            return

        front_path = None
        back_path = None

        if front_file is not None:
            front_image = upload_to_ndarray(front_file)
            front_path = save_capture_image(front_image, sticker["number"], "front")
        if back_file is not None:
            back_image = upload_to_ndarray(back_file)
            back_path = save_capture_image(back_image, sticker["number"], "back")

        registered = album_service.register_sticker(
            number,
            capture_mode=capture_mode.lower().replace(" + ", "+").replace(" ", "_"),
            image_front_path=str(front_path) if front_path else "",
            image_back_path=str(back_path) if back_path else "",
            source="streamlit",
        )
        st.success(
            f"Figurinha {registered['number']} registrada. Quantidade atual: {registered['count']}."
        )
        st.rerun()


def _render_capture_tab(album_service: AlbumService, pipeline: StickerVisionPipeline) -> None:
    st.markdown(
        """
        <style>
        .capture-hero {
            background: linear-gradient(135deg, #f7f0d9 0%, #fff9ed 50%, #eef6f1 100%);
            border: 1px solid #dccb9f;
            border-radius: 18px;
            padding: 1rem 1.25rem;
            margin-bottom: 1rem;
        }
        .capture-hero h3 {
            margin: 0 0 0.4rem 0;
            color: #17352b;
        }
        .capture-hero p {
            margin: 0;
            color: #3a403e;
        }
        </style>
        <div class="capture-hero">
            <h3>Scanner de figurinhas</h3>
            <p>Use o modo ao vivo para registrar mais rapido. Se a leitura nao estiver firme, troque para foto unica e confirme manualmente.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    capture_experience = st.segmented_control(
        "Experiencia de captura",
        options=["Scanner ao vivo", "Foto/Upload"],
        default="Scanner ao vivo",
    )

    if capture_experience == "Scanner ao vivo":
        render_live_scanner(album_service, pipeline)
        return

    _render_capture_manual_tab(album_service, pipeline)


def _render_album_tab(album_service: AlbumService, export_service: ExportService) -> None:
    st.subheader("Resumo do album")

    summary = album_service.summary()
    _render_metrics(summary)

    repeated_df = album_service.repeated()
    missing_df = album_service.missing()
    owned_df = album_service.owned()

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### Repetidas")
        st.dataframe(repeated_df, use_container_width=True, hide_index=True)
    with col2:
        st.markdown("#### Faltantes")
        st.dataframe(missing_df.head(50), use_container_width=True, hide_index=True)
        if len(missing_df) > 50:
            st.caption(f"Mostrando 50 de {len(missing_df)} faltantes.")

    st.markdown("#### Colecao registrada")
    st.dataframe(owned_df, use_container_width=True, hide_index=True)

    if st.button("Gerar export XLSX"):
        export_service.export_workbook(
            album_service.catalog(),
            album_service.collection(),
            summary,
            repeated_df,
            missing_df,
            DEFAULT_EXPORT_XLSX_PATH,
        )
        st.success(f"Exportado para {_safe_display_path(DEFAULT_EXPORT_XLSX_PATH)}")


def _render_trades_tab(album_service: AlbumService, trade_builder: TradeBoardBuilder, export_service: ExportService) -> None:
    st.subheader("Compartilhar e trocar")
    trade_board = trade_builder.build(album_service.catalog(), album_service.collection())
    offers_df = trade_board[trade_board["status"] == "offer"]
    wants_df = trade_board[trade_board["status"] == "want"]

    st.markdown("#### Disponiveis para troca")
    st.dataframe(offers_df, use_container_width=True, hide_index=True)

    st.markdown("#### Procurando")
    st.dataframe(wants_df.head(50), use_container_width=True, hide_index=True)

    summary = album_service.summary()
    if st.button("Exportar board de trocas"):
        trade_builder.export(trade_board, DEFAULT_TRADE_BOARD_PATH)
        export_service.export_share_summary_json(
            summary,
            offers_df,
            wants_df,
            DEFAULT_SHARE_JSON_PATH,
        )
        export_service.export_share_summary_html(
            summary,
            offers_df,
            wants_df,
            DEFAULT_SHARE_HTML_PATH,
        )
        st.success(
            "Arquivos exportados em "
            f"{_safe_display_path(EXPORTS_DIR)}"
        )


def _render_catalog_tab(album_service: AlbumService) -> None:
    st.subheader("Catalogo")
    catalog_df = album_service.catalog()
    st.write(f"Catalogo carregado: {len(catalog_df)} figurinhas")
    st.dataframe(catalog_df.head(100), use_container_width=True, hide_index=True)
    if len(catalog_df) > 100:
        st.caption("Mostrando as 100 primeiras linhas do catalogo.")


def run() -> None:
    st.set_page_config(
        page_title="My Vision Album",
        page_icon=":camera:",
        layout="wide",
    )
    st.title(DEFAULT_ALBUM_NAME)
    st.caption("Controle local de album de figurinhas com camera, OCR e export de trocas.")

    catalog_repo, _collection_store, album_service, trade_builder, export_service, pipeline = _prepare_services()

    if not DEFAULT_CATALOG_PATH.exists():
        st.error(
            "Catalogo seed nao encontrado. Rode `python -m src.catalog.bootstrap_seed` antes de abrir o app."
        )
        return

    with st.sidebar:
        st.markdown("### Arquivos")
        st.code(f"Catalogo: {_safe_display_path(DEFAULT_CATALOG_PATH)}")
        st.code(f"Colecao: {_safe_display_path(DEFAULT_COLLECTION_PATH)}")
        st.code(f"Exports: {_safe_display_path(EXPORTS_DIR)}")

    tabs = st.tabs(["Capturar", "Album", "Trocas", "Catalogo"])
    with tabs[0]:
        _render_capture_tab(album_service, pipeline)
    with tabs[1]:
        _render_album_tab(album_service, export_service)
    with tabs[2]:
        _render_trades_tab(album_service, trade_builder, export_service)
    with tabs[3]:
        _render_catalog_tab(album_service)


__all__ = ["run"]
