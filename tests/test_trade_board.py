from pathlib import Path

import pandas as pd

from src.catalog.repository import CatalogRepository
from src.sharing.trade_board import TradeBoardBuilder
from src.storage.collection_store import CollectionStore


def _write_catalog(path: Path) -> None:
    pd.DataFrame(
        [
            {
                "sticker_id": "s1",
                "number": "BRA 1",
                "name": "Team Logo",
                "team": "BRA",
                "section": "Brazil",
                "rarity": "foil",
                "album": "Test Album",
                "kind": "team logo",
                "front_hint": "Team Logo",
                "back_hint": "BRA 1",
                "source_url": "https://example.com",
            },
            {
                "sticker_id": "s2",
                "number": "BRA 2",
                "name": "Alisson",
                "team": "BRA",
                "section": "Brazil",
                "rarity": "standard",
                "album": "Test Album",
                "kind": "player",
                "front_hint": "Alisson",
                "back_hint": "BRA 2",
                "source_url": "https://example.com",
            },
        ]
    ).to_csv(path, index=False)


def test_trade_board_contains_offer_and_want(tmp_path: Path) -> None:
    catalog_path = tmp_path / "catalog.csv"
    collection_path = tmp_path / "collection.csv"
    _write_catalog(catalog_path)

    repo = CatalogRepository(catalog_path)
    store = CollectionStore(collection_path)
    sticker = repo.find_by_number("BRA 1")
    assert sticker is not None

    store.register(sticker, capture_mode="back")
    store.register(sticker, capture_mode="back")

    board = TradeBoardBuilder().build(repo.load(), store.load())

    statuses = set(board["status"].tolist())
    assert statuses == {"offer", "want"}
    offer_row = board[board["status"] == "offer"].iloc[0]
    assert offer_row["quantity"] == 1

