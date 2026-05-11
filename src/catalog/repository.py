from __future__ import annotations

from pathlib import Path

import pandas as pd


class CatalogRepository:
    REQUIRED_COLUMNS = [
        "sticker_id",
        "number",
        "name",
        "team",
        "section",
        "rarity",
        "album",
        "kind",
        "front_hint",
        "back_hint",
        "source_url",
    ]

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._catalog: pd.DataFrame | None = None

    @staticmethod
    def normalize_number(value: str) -> str:
        return " ".join(str(value).strip().upper().replace("-", " ").split())

    def load(self, force_reload: bool = False) -> pd.DataFrame:
        if self._catalog is not None and not force_reload:
            return self._catalog.copy()

        if not self.path.exists():
            raise FileNotFoundError(f"Catalog file not found: {self.path}")

        df = pd.read_csv(self.path, dtype=str).fillna("")
        self.validate(df)
        df["number_normalized"] = df["number"].map(self.normalize_number)
        self._catalog = df
        return df.copy()

    def validate(self, df: pd.DataFrame) -> None:
        missing = [column for column in self.REQUIRED_COLUMNS if column not in df.columns]
        if missing:
            raise ValueError(f"Catalog is missing columns: {missing}")
        if df["sticker_id"].duplicated().any():
            raise ValueError("Catalog contains duplicate sticker_id values.")
        if df["number"].map(self.normalize_number).duplicated().any():
            raise ValueError("Catalog contains duplicate sticker numbers.")

    def find_by_number(self, number: str) -> dict[str, str] | None:
        if not number:
            return None
        normalized = self.normalize_number(number)
        catalog = self.load()
        matches = catalog[catalog["number_normalized"] == normalized]
        if matches.empty:
            return None
        return matches.iloc[0].drop(labels=["number_normalized"]).to_dict()

