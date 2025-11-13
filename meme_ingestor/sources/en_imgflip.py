"""
Imgflip template metadata fetcher.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import BaseMemeSource, MemeRecord
from ..http_client import build_http_client
from ..normalizer import build_record


class ImgflipTemplateSource(BaseMemeSource):
    """Fetch meme templates from Imgflip API."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.client = build_http_client(self.config)

    def fetch(self) -> List[Dict[str, Any]]:
        try:
            params = self.config.get("params") or {}
            path = params.get("path", "get_memes")
            self.rate_limiter.wait()
            response = self.client.get(path)
            response.raise_for_status()
            data = response.json()
            return data.get("data", {}).get("memes", [])
        except Exception as exc:
            print(f"[WARN] ImgflipTemplateSource fetch failed: {exc}")
            return [
                {
                    "name": "Distracted Boyfriend",
                    "url": "https://imgflip.com/s/meme/Distracted-Boyfriend.jpg",
                    "width": 1200,
                    "height": 800,
                    "box_count": 3,
                }
            ]

    def normalize(self, payload: Dict[str, Any]) -> MemeRecord:
        media = {
            "template_url": payload.get("url"),
            "dimensions": {
                "width": payload.get("width"),
                "height": payload.get("height"),
            },
            "boxes": payload.get("box_count"),
        }
        return build_record(
            title=payload.get("name", "Imgflip Template"),
            summary="Imgflip meme template",
            origin="Imgflip",
            tags=["template", "imgflip"],
            language=self.language,
            media=media,
            source_id=self.source_id,
            source_type=self.source_type,
            metrics={
                "memes_created": payload.get("instances"),
            },
            raw=payload,
        )
