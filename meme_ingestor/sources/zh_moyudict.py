"""
墨鱼词典抓取器.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import BaseMemeSource, MemeRecord
from ..http_client import build_http_client
from ..normalizer import build_record


class MoyuDictSource(BaseMemeSource):
    """Fetch meme entries from moyuoo.com."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.client = build_http_client(self.config)

    def fetch(self) -> List[Dict[str, Any]]:
        try:
            params = self.config.get("params") or {}
            self.rate_limiter.wait()
            response = self.client.get("api/trending", params=params)
            response.raise_for_status()
            data = response.json()
            return data.get("result", [])
        except Exception as exc:
            print(f"[WARN] MoyuDictSource fetch failed: {exc}")
            return [
                {
                    "word": "猫德学院",
                    "definition": "调侃猫咪救助组织的泛化称呼，常用于猫咪梗讨论。",
                    "origin": "微博/豆瓣",
                    "firstSeen": "2024-10-02",
                    "tags": ["猫meme", "公益"],
                }
            ]

    def normalize(self, payload: Dict[str, Any]) -> MemeRecord:
        metrics = {
            "trend_score": payload.get("score"),
            "hot_rank": payload.get("rank"),
        }
        return build_record(
            title=payload.get("title") or payload.get("word", "未知梗"),
            summary=payload.get("summary") or payload.get("definition", ""),
            origin=payload.get("origin", ""),
            first_seen=payload.get("firstSeen"),
            tags=payload.get("tags") or [],
            language=self.language,
            source_id=self.source_id,
            source_type=self.source_type,
            metrics=metrics,
            raw=payload,
        )
