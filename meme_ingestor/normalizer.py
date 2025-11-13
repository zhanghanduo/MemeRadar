"""
Helpers to normalize meme payloads into the unified schema.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Iterable, List, Sequence

from .base import MemeRecord


SLUG_PATTERN = re.compile(r"[^a-z0-9]+")


def slugify(value: str) -> str:
    """Create a filesystem-friendly slug."""
    value = value.lower().strip()
    value = SLUG_PATTERN.sub("-", value)
    return value.strip("-") or "meme"


def normalize_tags(tags: Iterable[str]) -> List[str]:
    return sorted({tag.strip().lower() for tag in tags if tag})


def build_record(
    title: str,
    summary: str,
    *,
    origin: str = "",
    first_seen: str | datetime | None = None,
    tags: Sequence[str] | None = None,
    language: str = "zh",
    media: dict | None = None,
    source_id: str,
    source_type: str,
    metrics: dict | None = None,
    raw: dict | None = None,
) -> MemeRecord:
    if isinstance(first_seen, datetime):
        first_seen_str = first_seen.isoformat()
    else:
        first_seen_str = first_seen

    return MemeRecord(
        title=title,
        slug=slugify(title),
        summary=summary,
        origin=origin,
        first_seen=first_seen_str,
        tags=normalize_tags(tags or []),
        language=language,
        media=media or {},
        source_id=source_id,
        source_type=source_type,
        metrics=metrics or {},
        raw=raw or {},
    )
