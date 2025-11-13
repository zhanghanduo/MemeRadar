"""
Analytics helpers for meme data.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from .meme_service import MemeDataService
from .meme_sentiment import MemeSentimentClassifier
from ..utils.errors import DataNotFoundError, MCPError


class MemeAnalyticsService:
    """Provide trend analytics over meme datasets."""

    def __init__(self, project_root: Optional[str] = None):
        self.data_service = MemeDataService(project_root)
        self.sentiment = MemeSentimentClassifier()

    def analyze_trend(
        self,
        language: str = "zh",
        keyword: Optional[str] = None,
        days: int = 7,
        top_n: int = 10,
        sources: Optional[List[str]] = None,
    ) -> Dict:
        days = max(1, min(days, 30))
        available_dates = self.data_service.get_available_dates(language)
        if not available_dates:
            raise DataNotFoundError(
                f"未找到 {language} 的梗数据",
                suggestion="请先运行 meme_ingestor 生成数据"
            )

        cutoff_date = available_dates[-1] - timedelta(days=days - 1)
        target_dates = [dt for dt in available_dates if dt >= cutoff_date]
        if not target_dates:
            target_dates = [available_dates[-1]]

        time_series = []
        aggregate_counter = Counter()
        sample_memes = defaultdict(list)

        keyword_lower = keyword.lower() if keyword else None

        for dt in target_dates:
            try:
                records = self.data_service.load_records_for_date(language, dt)
            except DataNotFoundError:
                time_series.append({"date": dt.strftime("%Y-%m-%d"), "count": 0})
                continue

            filtered = self._filter_records(records, sources, keyword_lower)
            time_series.append({"date": dt.strftime("%Y-%m-%d"), "count": len(filtered)})

            for record in filtered:
                title = record.get("title", "unknown")
                aggregate_counter[title] += 1
                if len(sample_memes[title]) < 3:
                sentiment = self.sentiment.classify_record(record)
                sample_memes[title].append({
                    "summary": record.get("summary", "")[:160],
                    "source": record.get("source_id"),
                    "tone": sentiment["tone"],
                    "sentiment": sentiment["sentiment"],
                })

        top_memes = []
        for title, count in aggregate_counter.most_common(top_n):
            tone = sample_memes[title][0].get("tone") if sample_memes[title] else "neutral"
            sentiment = sample_memes[title][0].get("sentiment") if sample_memes[title] else "neutral"
            top_memes.append({
                "title": title,
                "occurrences": count,
                "samples": sample_memes[title],
                "tone": tone,
                "sentiment": sentiment,
            })

        result = {
            "success": True,
            "language": language,
            "keyword": keyword,
            "days": len(target_dates),
            "time_series": time_series,
            "top_memes": top_memes,
        }
        return result

    @staticmethod
    def _filter_records(
        records: List[Dict],
        sources: Optional[List[str]],
        keyword_lower: Optional[str],
    ) -> List[Dict]:
        def matches(record: Dict) -> bool:
            if keyword_lower:
                fields = [
                    record.get("title", ""),
                    record.get("summary", ""),
                    record.get("origin", ""),
                    " ".join(record.get("tags") or []),
                ]
                if not any(keyword_lower in (field or "").lower() for field in fields):
                    return False
            if sources and record.get("source_id") not in sources:
                return False
            return True

        return [record for record in records if matches(record)]
