"""
DailyHot 热梗榜抓取器.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import BaseMemeSource, MemeRecord
from ..http_client import build_http_client
from ..normalizer import build_record


class DailyHotApiSource(BaseMemeSource):
    """Fetch meme hot list from DailyHot API."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.client = build_http_client(self.config)

    def fetch(self) -> List[Dict[str, Any]]:
        try:
            params = self.config.get("params") or {}
            self.rate_limiter.wait()
            response = self.client.get("", params=params)
            response.raise_for_status()
            data = response.json()
            return data.get("data", data.get("items", []))
        except Exception as exc:
            print(f"[WARN] DailyHotApiSource fetch failed: {exc}")
            return [
                {
                    "title": "夺笋呐",
                    "summary": "调侃别人太离谱的口头禅，源于东北口音“多损呐”。",
                    "origin": "东北话梗、短视频",
                    "first_seen": "2024-11-20",
                    "tags": ["热梗", "口头禅"],
                    "heat": 8790,
                }
            ]

    def normalize(self, payload: Dict[str, Any]) -> MemeRecord:
        tags = payload.get("tags") or []
        metrics = {
            "heat": payload.get("heat"),
            "rank": payload.get("rank"),
        }
        return build_record(
            title=payload.get("title", "未知梗"),
            summary=payload.get("summary") or payload.get("desc") or "",
            origin=payload.get("origin", ""),
            first_seen=payload.get("first_seen"),
            tags=tags,
            language=self.language,
            source_id=self.source_id,
            source_type=self.source_type,
            metrics=metrics,
            raw=payload,
        )
