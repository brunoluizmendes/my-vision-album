from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StickerRecord:
    sticker_id: str
    number: str
    name: str
    team: str
    section: str
    rarity: str
    album: str
    kind: str = ""
    front_hint: str = ""
    back_hint: str = ""
    source_url: str = ""

