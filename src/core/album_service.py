from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

from src.catalog.repository import CatalogRepository
from src.storage.collection_store import CollectionStore


@dataclass
class AlbumSummary:
    total_stickers: int
    owned_unique: int
    missing_total: int
    repeated_unique: int
    duplicate_copies: int
    completion_rate: float


class AlbumService:
    def __init__(self, catalog_repo: CatalogRepository, collection_store: CollectionStore):
        self.catalog_repo = catalog_repo
        self.collection_store = collection_store

    def catalog(self) -> pd.DataFrame:
        return self.catalog_repo.load()

    def collection(self) -> pd.DataFrame:
        return self.collection_store.load()

    def find_sticker(self, number: str) -> dict[str, str] | None:
        return self.catalog_repo.find_by_number(number)

    def register_sticker(
        self,
        number: str,
        capture_mode: str,
        image_front_path: str = "",
        image_back_path: str = "",
        source: str = "manual",
    ) -> dict[str, str | int]:
        sticker = self.find_sticker(number)
        if sticker is None:
            raise ValueError(f"Sticker not found in catalog: {number}")
        return self.collection_store.register(
            sticker,
            capture_mode=capture_mode,
            image_front_path=image_front_path,
            image_back_path=image_back_path,
            source=source,
        )

    def summary(self) -> dict[str, float | int]:
        catalog_df = self.catalog()
        collection_df = self.collection()

        total_stickers = len(catalog_df)
        owned_unique = int((collection_df["count"] > 0).sum())
        duplicate_copies = int((collection_df["count"].clip(lower=1) - 1).sum())
        repeated_unique = int((collection_df["count"] > 1).sum())
        missing_total = total_stickers - owned_unique
        completion_rate = (owned_unique / total_stickers * 100) if total_stickers else 0.0

        return asdict(
            AlbumSummary(
                total_stickers=total_stickers,
                owned_unique=owned_unique,
                missing_total=missing_total,
                repeated_unique=repeated_unique,
                duplicate_copies=duplicate_copies,
                completion_rate=completion_rate,
            )
        )

    def owned(self) -> pd.DataFrame:
        collection_df = self.collection()
        if collection_df.empty:
            return collection_df
        catalog_df = self.catalog()
        merged = collection_df.merge(
            catalog_df.drop(columns=["number_normalized"]),
            on=["sticker_id", "number"],
            how="left",
        )
        preferred_columns = [
            "number",
            "name",
            "team",
            "section",
            "count",
            "capture_mode",
            "last_seen_at",
        ]
        return merged[preferred_columns].sort_values(by="number").reset_index(drop=True)

    def repeated(self) -> pd.DataFrame:
        owned = self.owned()
        if owned.empty:
            return pd.DataFrame(columns=["number", "name", "team", "count"])
        repeated = owned[owned["count"] > 1].copy()
        return repeated.sort_values(by=["count", "number"], ascending=[False, True]).reset_index(drop=True)

    def missing(self) -> pd.DataFrame:
        catalog_df = self.catalog().drop(columns=["number_normalized"]).copy()
        collection_df = self.collection()
        if collection_df.empty:
            return catalog_df
        owned_ids = set(collection_df["sticker_id"].tolist())
        missing = catalog_df[~catalog_df["sticker_id"].isin(owned_ids)].copy()
        return missing.sort_values(by="number").reset_index(drop=True)

