from pathlib import Path

import pandas as pd

from src.catalog.repository import CatalogRepository
from src.core.album_service import AlbumService
from src.storage.collection_store import CollectionStore


def _write_catalog(path: Path) -> None:
    df = pd.DataFrame(
        [
            {
                "sticker_id": "album__bra_1",
                "number": "BRA 1",
                "name": "Team Logo",
                "team": "BRA",
                "section": "Brazil",
                "rarity": "foil",
                "album": "Test Album",
                "kind": "team logo",
                "front_hint": "Team Logo",
                "back_hint": "BRA 1",
                "source_url": "https://example.com/bra",
            },
            {
                "sticker_id": "album__bra_2",
                "number": "BRA 2",
                "name": "Alisson",
                "team": "BRA",
                "section": "Brazil",
                "rarity": "standard",
                "album": "Test Album",
                "kind": "player",
                "front_hint": "Alisson",
                "back_hint": "BRA 2",
                "source_url": "https://example.com/bra",
            },
            {
                "sticker_id": "album__arg_1",
                "number": "ARG 1",
                "name": "Team Logo",
                "team": "ARG",
                "section": "Argentina",
                "rarity": "foil",
                "album": "Test Album",
                "kind": "team logo",
                "front_hint": "Team Logo",
                "back_hint": "ARG 1",
                "source_url": "https://example.com/arg",
            },
        ]
    )
    df.to_csv(path, index=False)


def test_summary_updates_after_registering_duplicates(tmp_path: Path) -> None:
    catalog_path = tmp_path / "catalog.csv"
    collection_path = tmp_path / "collection.csv"
    _write_catalog(catalog_path)

    service = AlbumService(CatalogRepository(catalog_path), CollectionStore(collection_path))
    service.register_sticker("BRA 1", capture_mode="back")
    service.register_sticker("BRA 1", capture_mode="back")
    service.register_sticker("ARG 1", capture_mode="front")

    summary = service.summary()

    assert summary["total_stickers"] == 3
    assert summary["owned_unique"] == 2
    assert summary["missing_total"] == 1
    assert summary["repeated_unique"] == 1
    assert summary["duplicate_copies"] == 1


def test_missing_returns_catalog_rows_not_owned(tmp_path: Path) -> None:
    catalog_path = tmp_path / "catalog.csv"
    collection_path = tmp_path / "collection.csv"
    _write_catalog(catalog_path)

    service = AlbumService(CatalogRepository(catalog_path), CollectionStore(collection_path))
    service.register_sticker("BRA 2", capture_mode="back")

    missing = service.missing()

    assert list(missing["number"]) == ["ARG 1", "BRA 1"]

