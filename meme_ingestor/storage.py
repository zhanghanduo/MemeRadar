"""
Persistence helpers for meme ingestion output.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .base import MemeRecord


def build_output_path(
    root: Path,
    language: str,
    source_id: str,
    timestamp: datetime | None = None,
    suffix: str = ".jsonl",
) -> Path:
    timestamp = timestamp or datetime.now()
    date_folder = timestamp.strftime("%Y年%m月%d日")
    txt_folder = root / language / date_folder / "txt"
    txt_folder.mkdir(parents=True, exist_ok=True)
    filename = f"{source_id}-{timestamp.strftime('%Y%m%d-%H%M%S')}{suffix}"
    return txt_folder / filename


def persist_records(
    records: Iterable[MemeRecord],
    destination: Path,
) -> Path:
    """
    Save meme records to disk using newline-delimited JSON for now.

    The parser can evolve later to support richer formatting.
    """
    with destination.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record.__dict__, ensure_ascii=False) + "\n")
    return destination
