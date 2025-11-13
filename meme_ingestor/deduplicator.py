"""
LLM-assisted deduplication for meme records.
"""

from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - optional dependency fallback
    OpenAI = None

from .normalizer import slugify


class MemeDeduplicator:
    """
    Merge duplicate meme records detected across sources.

    Workflow:
    1. Group records by normalized slug/title.
    2. For singletons (or when LLM disabled) keep the representative record.
    3. For clusters with multiple sources, call the configured LLM model to
       generate a unified summary/alias list.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
    ):
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.enabled = bool(self.api_key and OpenAI)
        self.client = OpenAI(api_key=self.api_key) if self.enabled else None

    def deduplicate(self, records: List[Dict]) -> List[Dict]:
        clusters = {}
        for record in records:
            key = self._cluster_key(record)
            clusters.setdefault(key, []).append(record)

        deduped: List[Dict] = []
        for key, bucket in clusters.items():
            if len(bucket) == 1 or not self.enabled:
                deduped.append(self._select_representative(bucket))
            else:
                merged = self._llm_merge(bucket)
                merged["slug"] = key
                deduped.append(merged)
        return deduped

    @staticmethod
    def _cluster_key(record: Dict) -> str:
        if record.get("slug"):
            return record["slug"]
        return slugify(record.get("title", "meme"))

    @staticmethod
    def _select_representative(bucket: List[Dict]) -> Dict:
        def score(item: Dict) -> float:
            metrics = item.get("metrics") or {}
            for key in ("heat", "trend_score", "popularity", "views"):
                value = metrics.get(key)
                if value is not None:
                    try:
                        return float(value)
                    except (ValueError, TypeError):
                        continue
            return 0.0

        return max(bucket, key=score)

    def _llm_merge(self, bucket: List[Dict]) -> Dict:
        prompt = self._build_prompt(bucket)
        try:
            response = self.client.responses.create(
                model=self.model,
                input=[
                    {
                        "role": "system",
                        "content": "You are a bilingual meme analyst. Generate concise JSON summaries.",
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                response_format={"type": "json_object"},
            )
            content = response.output[0].content[0].text
            merged = json.loads(content)
            return {
                "title": merged.get("title") or bucket[0].get("title"),
                "summary": merged.get("summary") or bucket[0].get("summary", ""),
                "origin": merged.get("origin") or bucket[0].get("origin", ""),
                "tags": merged.get("tags") or bucket[0].get("tags", []),
                "language": bucket[0].get("language", "zh"),
                "source_id": "deduplicated",
                "source_type": "llm_merge",
                "metrics": {
                    "sources_merged": len(bucket),
                },
                "aliases": merged.get("aliases", []),
                "raw": {"merged_from": [item.get("source_id") for item in bucket]},
            }
        except Exception as exc:
            print(f"[WARN] LLM merge失败，采用代表记录: {exc}")
            return self._select_representative(bucket)

    @staticmethod
    def _build_prompt(bucket: List[Dict]) -> str:
        entries = []
        for item in bucket:
            entries.append(
                {
                    "title": item.get("title"),
                    "summary": item.get("summary"),
                    "origin": item.get("origin"),
                    "tags": item.get("tags"),
                    "source": item.get("source_id"),
                }
            )
        return (
            "根据以下梗条目生成合并结果，返回JSON，字段包括"
            " title, summary, origin, tags(数组), aliases(数组)。\n"
            f"{json.dumps(entries, ensure_ascii=False)}"
        )
