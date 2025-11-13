"""
Meme data service built on top of ParserService.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from .parser_service import ParserService
from .cache_service import get_cache
from ..utils.errors import DataNotFoundError
from meme_ingestor.deduplicator import MemeDeduplicator


class MemeDataService:
    """Provide high-level meme queries for MCP tools."""

    DATE_PATTERN = re.compile(r"(\d{4})年(\d{2})月(\d{2})日")

    def __init__(self, project_root: Optional[str] = None):
        self.parser = ParserService(project_root)
        self.cache = get_cache()
        self.meme_root = self.parser.project_root / "output" / "memes"
        self.deduplicator = MemeDeduplicator()

    def _language_root(self, language: str) -> Path:
        return self.meme_root / language

    def get_available_dates(self, language: str) -> List[datetime]:
        return self._list_available_dates(language)

    def load_records_for_date(self, language: str, target_date: datetime) -> List[Dict]:
        return self._load_records_for_date(language, target_date)

    def _list_available_dates(self, language: str) -> List[datetime]:
        lang_root = self._language_root(language)
        if not lang_root.exists():
            return []

        dates: List[datetime] = []
        for child in lang_root.iterdir():
            if child.is_dir():
                match = self.DATE_PATTERN.match(child.name)
                if match:
                    try:
                        dt = datetime(
                            int(match.group(1)),
                            int(match.group(2)),
                            int(match.group(3)),
                        )
                        dates.append(dt)
                    except ValueError:
                        continue
        return sorted(dates)

    def _load_records_for_date(self, language: str, target_date: datetime) -> List[Dict]:
        return self.parser.read_meme_records_for_date(
            language=language,
            date=target_date,
            output_root=self.meme_root,
        )

    def get_latest_memes(
        self,
        language: str = "zh",
        limit: int = 50,
        sources: Optional[List[str]] = None,
    ) -> Dict:
        cache_key = f"latest_memes:{language}:{limit}:{','.join(sorted(sources or []))}"
        cached = self.cache.get(cache_key, ttl=600)
        if cached:
            return cached

        available_dates = self._list_available_dates(language)
        if not available_dates:
            raise DataNotFoundError(
                f"未找到 {language} 的梗数据",
                suggestion="请先运行 meme_ingestor 生成数据"
            )
        latest_date = available_dates[-1]
        records = self._load_records_for_date(language, latest_date)
        filtered = self._filter_records(records, sources)
        deduped = self.deduplicator.deduplicate(filtered)
        sorted_records = self._sort_records(deduped)[:limit]

        result = {
            "language": language,
            "date": latest_date.strftime("%Y-%m-%d"),
            "total": len(filtered),
            "unique": len(deduped),
            "returned": len(sorted_records),
            "memes": sorted_records,
        }
        self.cache.set(cache_key, result)
        return result

    def search_memes_by_keyword(
        self,
        keyword: str,
        language: str = "zh",
        days: int = 3,
        limit: int = 50,
        sources: Optional[List[str]] = None,
    ) -> Dict:
        days = max(1, min(days, 30))
        cache_key = f"search_memes:{language}:{keyword}:{days}:{limit}:{','.join(sorted(sources or []))}"
        cached = self.cache.get(cache_key, ttl=300)
        if cached:
            return cached

        available_dates = self._list_available_dates(language)
        if not available_dates:
            raise DataNotFoundError(
                f"未找到 {language} 的梗数据",
                suggestion="请先运行 meme_ingestor 生成数据"
            )

        recent_dates = [dt for dt in available_dates if dt >= available_dates[-1] - timedelta(days=days - 1)]
        keyword_lower = keyword.lower()
        matches: List[Dict] = []

        for dt in reversed(recent_dates):
            try:
                records = self._load_records_for_date(language, dt)
            except DataNotFoundError:
                continue

            for record in self._filter_records(records, sources):
                if self._matches_keyword(record, keyword_lower):
                    record_copy = dict(record)
                    record_copy["date"] = dt.strftime("%Y-%m-%d")
                    matches.append(record_copy)

        deduped = self.deduplicator.deduplicate(matches)
        sorted_matches = self._sort_records(deduped)[:limit]
        result = {
            "language": language,
            "keyword": keyword,
            "searched_days": days,
            "total_found": len(matches),
            "unique": len(deduped),
            "returned": len(sorted_matches),
            "memes": sorted_matches,
        }
        self.cache.set(cache_key, result)
        return result

    @staticmethod
    def _matches_keyword(record: Dict, keyword_lower: str) -> bool:
        fields = [
            record.get("title", ""),
            record.get("summary", ""),
            record.get("origin", ""),
            " ".join(record.get("tags") or []),
        ]
        return any(keyword_lower in (field or "").lower() for field in fields)

    @staticmethod
    def _filter_records(records: List[Dict], sources: Optional[List[str]]) -> List[Dict]:
        if not sources:
            return records
        allowed = set(sources)
        return [record for record in records if record.get("source_id") in allowed]

    @staticmethod
    def _sort_records(records: List[Dict]) -> List[Dict]:
        def score(item: Dict) -> float:
            metrics = item.get("metrics") or {}
            keys = [
                "heat",
                "trend_score",
                "popularity",
                "views",
                "rank",
                "hot_rank",
            ]
            for key in keys:
                value = metrics.get(key)
                if value is not None:
                    try:
                        return float(value)
                    except (ValueError, TypeError):
                        continue
            return 0.0

        return sorted(records, key=score, reverse=True)
