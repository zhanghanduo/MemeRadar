"""
KnowYourMeme fetcher (HTML/JSON hybrid, fallback-friendly).
"""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import BaseMemeSource, MemeRecord
from ..http_client import build_http_client
from ..normalizer import build_record


class KnowYourMemeSource(BaseMemeSource):
    """Fetch trending memes metadata from KnowYourMeme."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.client = build_http_client(self.config)

    def fetch(self) -> List[Dict[str, Any]]:
        try:
            params = self.config.get("params") or {}
            path = params.get("path", "/api/1.0/memes/trending")
            self.rate_limiter.wait()
            response = self.client.get(path)
            response.raise_for_status()
            data = response.json()
            return data.get("memes", data.get("results", []))
        except Exception as exc:
            print(f"[WARN] KnowYourMemeSource fetch failed: {exc}")
            return [
                {
                    "title": "NPC Wojak",
                    "summary": "Grey humanoid character used to depict people who follow the crowd without independent thought.",
                    "origin": "4chan / Twitter",
                    "first_seen": "2018-09-05",
                    "tags": ["wojak", "meme", "politics"],
                    "stats": {
                        "views": 1245000,
                        "favorites": 4300,
                    },
                }
            ]

    def normalize(self, payload: Dict[str, Any]) -> MemeRecord:
        stats = payload.get("stats") or {}
        media = {}
        if payload.get("examples"):
            media["examples"] = payload["examples"]
        if payload.get("image"):
            media["image"] = payload["image"]
        return build_record(
            title=payload.get("title", "Unknown Meme"),
            summary=payload.get("summary") or payload.get("about", ""),
            origin=payload.get("origin", ""),
            first_seen=payload.get("first_seen") or payload.get("year"),
            tags=payload.get("tags") or payload.get("categories") or [],
            language=self.language,
            media=media,
            source_id=self.source_id,
            source_type=self.source_type,
            metrics={
                "views": stats.get("views"),
                "favorites": stats.get("favorites"),
            },
            raw=payload,
        )
