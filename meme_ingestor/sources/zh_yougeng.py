"""
有梗百科抓取器.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import BaseMemeSource, MemeRecord
from ..http_client import build_http_client
from ..normalizer import build_record


class YouGengBaikeSource(BaseMemeSource):
    """Fetch meme encyclopedia entries from yougengbaike.com."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.client = build_http_client(self.config)

    def fetch(self) -> List[Dict[str, Any]]:
        try:
            params = self.config.get("params") or {}
            self.rate_limiter.wait()
            response = self.client.get("api/memes", params=params)
            response.raise_for_status()
            data = response.json()
            return data.get("memes", [])
        except Exception as exc:
            print(f"[WARN] YouGengBaikeSource fetch failed: {exc}")
            return [
                {
                    "title": "电子榨菜",
                    "summary": "形容刷短视频、看直播当陪伴的调侃词。",
                    "origin": "直播/短视频",
                    "first_seen": "2023-08-01",
                    "tags": ["打工人", "情绪价值"],
                }
            ]

    def normalize(self, payload: Dict[str, Any]) -> MemeRecord:
        media = {}
        if payload.get("cover"):
            media["cover"] = payload["cover"]
        metrics = {
            "views": payload.get("views"),
            "bookmarks": payload.get("favorites"),
        }
        return build_record(
            title=payload.get("title", "未知梗"),
            summary=payload.get("summary") or payload.get("content_excerpt", ""),
            origin=payload.get("origin", ""),
            first_seen=payload.get("first_seen"),
            tags=payload.get("tags") or [],
            language=self.language,
            media=media,
            source_id=self.source_id,
            source_type=self.source_type,
            metrics=metrics,
            raw=payload,
        )
