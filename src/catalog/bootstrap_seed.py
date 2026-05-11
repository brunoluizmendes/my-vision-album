from __future__ import annotations

import csv
import re
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from src.config.settings import DEFAULT_ALBUM_ID, DEFAULT_ALBUM_NAME, DEFAULT_CATALOG_PATH


ALBUM_URL = "https://scanini.app/albums/world-cup-2026"
TEAM_PREFIX = "/teams/"
KNOWN_KINDS = [
    "team logo",
    "team photo",
    "player",
    "fwc special",
    "panini logo",
]


def slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower())
    return cleaned.strip("_")


def parse_sticker_text(text: str) -> dict[str, str]:
    compact = " ".join(text.split())
    rarity = "foil" if " foil" in compact else "standard"
    compact = compact.replace(" · foil", "").replace(" foil", "")

    number = ""
    remainder = compact

    parts = compact.split()
    if len(parts) >= 2 and parts[0].isalpha() and parts[1].isdigit():
        number = f"{parts[0]} {parts[1]}"
        remainder = " ".join(parts[2:])
    elif parts and parts[0].isdigit():
        number = parts[0]
        remainder = " ".join(parts[1:])

    kind = "unknown"
    for candidate in KNOWN_KINDS:
        if remainder.lower().endswith(candidate):
            kind = candidate
            remainder = remainder[: -len(candidate)].strip()
            break

    name = remainder.strip() or number
    return {
        "number": number,
        "name": name,
        "kind": kind,
        "rarity": rarity,
    }


def fetch_soup(url: str) -> BeautifulSoup:
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def extract_team_links(album_soup: BeautifulSoup) -> list[str]:
    links = []
    for anchor in album_soup.find_all("a", href=True):
        href = anchor["href"]
        if not href.startswith(TEAM_PREFIX):
            continue
        if href == "/teams":
            continue
        full_url = urljoin(ALBUM_URL, href)
        if full_url not in links:
            links.append(full_url)
    return links


def extract_records(team_url: str) -> list[dict[str, str]]:
    soup = fetch_soup(team_url)
    title = soup.find("h1")
    section_name = title.get_text(" ", strip=True).replace(" stickers.", "").strip() if title else "Unknown"
    records: list[dict[str, str]] = []

    for item in soup.find_all("li"):
        raw_text = item.get_text(" ", strip=True)
        parsed = parse_sticker_text(raw_text)
        if not parsed["number"]:
            continue

        team = parsed["number"].split()[0] if " " in parsed["number"] else section_name
        sticker_id = f"{DEFAULT_ALBUM_ID}__{slugify(parsed['number'])}"
        records.append(
            {
                "sticker_id": sticker_id,
                "number": parsed["number"],
                "name": parsed["name"],
                "team": team,
                "section": section_name,
                "rarity": parsed["rarity"],
                "album": DEFAULT_ALBUM_NAME,
                "kind": parsed["kind"],
                "front_hint": parsed["name"],
                "back_hint": parsed["number"],
                "source_url": team_url,
            }
        )
    return records


def build_seed() -> list[dict[str, str]]:
    album_soup = fetch_soup(ALBUM_URL)
    team_links = extract_team_links(album_soup)
    all_records: list[dict[str, str]] = []
    for team_url in team_links:
        all_records.extend(extract_records(team_url))

    deduped: dict[str, dict[str, str]] = {}
    for record in all_records:
        deduped[record["sticker_id"]] = record

    return sorted(deduped.values(), key=lambda row: row["number"])


def write_seed(records: list[dict[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = [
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
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(records)


def main() -> None:
    records = build_seed()
    write_seed(records, DEFAULT_CATALOG_PATH)
    print(f"Wrote {len(records)} stickers to {DEFAULT_CATALOG_PATH}")


if __name__ == "__main__":
    main()

