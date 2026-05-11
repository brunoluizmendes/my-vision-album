from pathlib import Path

from src.storage.collection_store import CollectionStore


def test_register_new_sticker_creates_row(tmp_path: Path) -> None:
    store = CollectionStore(tmp_path / "collection.csv")
    sticker = {"sticker_id": "test__1", "number": "BRA 1"}

    row = store.register(sticker, capture_mode="back", source="test")

    assert row["number"] == "BRA 1"
    assert row["count"] == 1
    loaded = store.load()
    assert len(loaded) == 1


def test_register_duplicate_increments_count(tmp_path: Path) -> None:
    store = CollectionStore(tmp_path / "collection.csv")
    sticker = {"sticker_id": "test__1", "number": "BRA 1"}

    store.register(sticker, capture_mode="back", source="test")
    row = store.register(sticker, capture_mode="back", source="test")

    assert row["count"] == 2
    loaded = store.load()
    assert int(loaded.iloc[0]["count"]) == 2

