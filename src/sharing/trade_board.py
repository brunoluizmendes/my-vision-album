from __future__ import annotations

from pathlib import Path

import pandas as pd


class TradeBoardBuilder:
    def build(self, catalog_df: pd.DataFrame, collection_df: pd.DataFrame) -> pd.DataFrame:
        offers = pd.DataFrame(columns=["status", "number", "name", "team", "section", "quantity"])
        wants = pd.DataFrame(columns=["status", "number", "name", "team", "section", "quantity"])

        if not collection_df.empty:
            owned = collection_df.merge(
                catalog_df.drop(columns=["number_normalized"]),
                on=["sticker_id", "number"],
                how="left",
            )
            offers = owned[owned["count"] > 1].copy()
            if not offers.empty:
                offers["status"] = "offer"
                offers["quantity"] = offers["count"] - 1
                offers = offers[["status", "number", "name", "team", "section", "quantity"]]

        if not catalog_df.empty:
            owned_ids = set(collection_df["sticker_id"].tolist()) if not collection_df.empty else set()
            wants = catalog_df[~catalog_df["sticker_id"].isin(owned_ids)].copy()
            if not wants.empty:
                wants["status"] = "want"
                wants["quantity"] = 1
                wants = wants[["status", "number", "name", "team", "section", "quantity"]]

        board = pd.concat([offers, wants], ignore_index=True)
        if board.empty:
            return pd.DataFrame(columns=["status", "number", "name", "team", "section", "quantity"])
        return board.sort_values(by=["status", "number"]).reset_index(drop=True)

    def export(self, trade_board_df: pd.DataFrame, path: str | Path) -> None:
        export_path = Path(path)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        trade_board_df.to_csv(export_path, index=False)

