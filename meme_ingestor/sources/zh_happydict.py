"""
小嗨词典（HappyDict）抓取器.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import BaseMemeSource, MemeRecord
from ..http_client import build_http_client
from ..normalizer import build_record


class HappyDictSource(BaseMemeSource):
    """Fetch trending entries from happydict.cn API."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.client = build_http_client(self.config)

    def fetch(self) -> List[Dict[str, Any]]:
        try:
            self.rate_limiter.wait()
            response = self.client.get("", params=self.config.get("params"))
            response.raise_for_status()
            data = response.json()
            return data.get("items", [])
        except Exception as exc:
            # Fallback sample payload to keep pipeline usable offline
            print(f"[WARN] HappyDictSource fetch failed: {exc}")
            return [
                {
                    "title": "显眼包",
                    "summary": "指在社交场合格外吸睛的人或行为。",
                    "origin": "综艺节目/短视频平台",
                    "firstSeen": "2024-12-01",
                    "tags": ["抽象文化", "整活"],
                    "examples": ["他又在开会里当显眼包了"],
                }
            ]

    def normalize(self, payload: Dict[str, Any]) -> MemeRecord:
        title = payload.get("title") or payload.get("word") or "未命名梗"
        summary = payload.get("summary") or payload.get("definition") or ""
        tags = payload.get("tags") or payload.get("keywords") or []
        metrics = {
            "popularity": payload.get("popularity"),
            "heat": payload.get("heat"),
        }
        media = {}
        if payload.get("image"):
            media["image"] = payload["image"]
        return build_record(
            title=title,
            summary=summary,
            origin=payload.get("origin", ""),
            first_seen=payload.get("firstSeen"),
            tags=tags,
            language=self.language,
            media=media,
            source_id=self.source_id,
            source_type=self.source_type,
            metrics=metrics,
            raw=payload,
        )
