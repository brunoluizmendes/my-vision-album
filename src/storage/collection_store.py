from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


class CollectionStore:
    COLUMNS = [
        "sticker_id",
        "number",
        "count",
        "first_seen_at",
        "last_seen_at",
        "capture_mode",
        "image_front_path",
        "image_back_path",
        "source",
    ]

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> pd.DataFrame:
        if not self.path.exists():
            return pd.DataFrame(columns=self.COLUMNS)

        df = pd.read_csv(self.path, dtype=str).fillna("")
        if df.empty:
            return pd.DataFrame(columns=self.COLUMNS)
        df["count"] = df["count"].astype(int)
        return df[self.COLUMNS]

    def save(self, df: pd.DataFrame) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        df_to_save = df.copy()
        df_to_save["count"] = df_to_save["count"].astype(int)
        df_to_save.to_csv(self.path, index=False)

    def register(
        self,
        sticker: dict[str, str],
        capture_mode: str,
        image_front_path: str = "",
        image_back_path: str = "",
        source: str = "manual",
    ) -> dict[str, str | int]:
        now = datetime.now(timezone.utc).isoformat()
        df = self.load()

        if not df.empty and sticker["sticker_id"] in set(df["sticker_id"].tolist()):
            mask = df["sticker_id"] == sticker["sticker_id"]
            df.loc[mask, "count"] = df.loc[mask, "count"] + 1
            df.loc[mask, "last_seen_at"] = now
            if capture_mode:
                df.loc[mask, "capture_mode"] = capture_mode
            if image_front_path:
                df.loc[mask, "image_front_path"] = image_front_path
            if image_back_path:
                df.loc[mask, "image_back_path"] = image_back_path
            if source:
                df.loc[mask, "source"] = source
            self.save(df)
            row = df.loc[mask].iloc[0].to_dict()
            row["count"] = int(row["count"])
            return row

        row = {
            "sticker_id": sticker["sticker_id"],
            "number": sticker["number"],
            "count": 1,
            "first_seen_at": now,
            "last_seen_at": now,
            "capture_mode": capture_mode,
            "image_front_path": image_front_path,
            "image_back_path": image_back_path,
            "source": source,
        }
        df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
        self.save(df)
        return row

