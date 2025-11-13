"""
Base classes and datamodels for meme ingestion.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .rate_limiter import RateLimiter


@dataclass
class MemeRecord:
    """
    Unified schema for meme entries collected from heterogeneous sources.

    The schema intentionally mirrors the plan defined in docs/meme_todo.md
    so downstream services can rely on consistent keys regardless of source.
    """

    title: str
    slug: str
    summary: str = ""
    origin: str = ""
    first_seen: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    language: str = "zh"
    media: Dict[str, Any] = field(default_factory=dict)
    source_id: str = ""
    source_type: str = ""
    metrics: Dict[str, Any] = field(default_factory=dict)
    raw: Dict[str, Any] = field(default_factory=dict)


class BaseMemeSource(ABC):
    """
    Abstract base class every meme data source should inherit from.

    Child classes focus on two tasks:
    1. Fetch raw payloads from upstream APIs/web pages (possibly paginated).
    2. Convert payloads into `MemeRecord` objects via `normalize`.
    """

    source_id: str
    language: str
    source_type: str

    def __init__(
        self,
        source_id: str,
        language: str = "zh",
        source_type: str = "",
        config: Optional[Dict[str, Any]] = None,
    ):
        self.source_id = source_id
        self.language = language
        self.source_type = source_type or self.__class__.__name__.lower()
        self.config = config or {}
        min_interval_ms = self.config.get("min_interval_ms")
        if min_interval_ms is None:
            min_interval_ms = self.config.get("request_interval_ms", 1500)
        self.rate_limiter = RateLimiter(max(min_interval_ms, 0) / 1000.0)

    @abstractmethod
    def fetch(self) -> List[Dict[str, Any]]:
        """Return raw payloads from upstream (JSON, HTML nodes, etc.)."""

    @abstractmethod
    def normalize(self, payload: Dict[str, Any]) -> MemeRecord:
        """Convert a single payload to the unified `MemeRecord` schema."""

    def run(self) -> List[MemeRecord]:
        """
        Fetch + normalize convenience helper.

        Returns:
            A list of MemeRecord objects ready for persistence.
        """
        records: List[MemeRecord] = []
        for payload in self.fetch():
            try:
                record = self.normalize(payload)
                records.append(record)
            except Exception as exc:  # pragma: no cover - placeholder logging
                # Future implementation should replace with structured logging.
                print(f"[WARN] Failed to normalize payload for {self.source_id}: {exc}")
        return records
