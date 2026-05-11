from __future__ import annotations

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
CATALOGS_DIR = DATA_DIR / "catalogs"
EXPORTS_DIR = DATA_DIR / "exports"
IMAGES_DIR = DATA_DIR / "images"

DEFAULT_ALBUM_ID = "panini_world_cup_2026"
DEFAULT_ALBUM_NAME = "Panini FIFA World Cup 2026"

DEFAULT_CATALOG_PATH = CATALOGS_DIR / f"{DEFAULT_ALBUM_ID}.csv"
DEFAULT_COLLECTION_PATH = DATA_DIR / "user_collection.csv"
DEFAULT_TRADE_BOARD_PATH = EXPORTS_DIR / "trade_board.csv"
DEFAULT_SHARE_JSON_PATH = EXPORTS_DIR / "share_summary.json"
DEFAULT_SHARE_HTML_PATH = EXPORTS_DIR / "share_summary.html"
DEFAULT_EXPORT_XLSX_PATH = EXPORTS_DIR / "album_summary.xlsx"

LIVE_CONFIDENCE_THRESHOLD = 0.60
LIVE_STABLE_FRAMES_REQUIRED = 3
LIVE_SAME_CODE_COOLDOWN_SECONDS = 3.0
LIVE_CAPTURE_INTERVAL_SECONDS = 0.6

for directory in [DATA_DIR, CATALOGS_DIR, EXPORTS_DIR, IMAGES_DIR]:
    directory.mkdir(parents=True, exist_ok=True)
