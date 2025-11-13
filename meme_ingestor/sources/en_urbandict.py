"""
Urban Dictionary fetcher.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import BaseMemeSource, MemeRecord
from ..http_client import build_http_client
from ..normalizer import build_record


class UrbanDictionarySource(BaseMemeSource):
    """Fetch random slang/meme entries from Urban Dictionary."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.client = build_http_client(self.config)

    def fetch(self) -> List[Dict[str, Any]]:
        try:
            params = self.config.get("params") or {}
            path = params.get("path", "v0/random")
            self.rate_limiter.wait()
            response = self.client.get(path)
            response.raise_for_status()
            data = response.json()
            return data.get("list", [])
        except Exception as exc:
            print(f"[WARN] UrbanDictionarySource fetch failed: {exc}")
            return [
                {
                    "word": "Quiet quitting",
                    "definition": "Doing only what's required at work without going above and beyond.",
                    "example": "Ever since the layoffs, half the team is quiet quitting.",
                    "permalink": "https://www.urbandictionary.com/define.php?term=Quiet%20quitting",
                    "thumbs_up": 1500,
                    "thumbs_down": 120,
                    "written_on": "2022-08-12",
                }
            ]

    def normalize(self, payload: Dict[str, Any]) -> MemeRecord:
        media = {}
        if payload.get("permalink"):
            media["permalink"] = payload["permalink"]
        tags = ["slang", "urban-dictionary"]
        return build_record(
            title=payload.get("word", "Urban Slang"),
            summary=payload.get("definition", ""),
            origin="Urban Dictionary",
            first_seen=payload.get("written_on"),
            tags=tags,
            language=self.language,
            media=media,
            source_id=self.source_id,
            source_type=self.source_type,
            metrics={
                "thumbs_up": payload.get("thumbs_up"),
                "thumbs_down": payload.get("thumbs_down"),
            },
            raw=payload,
        )
