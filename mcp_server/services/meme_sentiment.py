"""
Rule-based sentiment/tonality classifier for meme records.
"""

from __future__ import annotations

from typing import Dict, Iterable


class MemeSentimentClassifier:
    """Lightweight classifier that tags memes with tone + sentiment."""

    def __init__(self):
        self.tone_keywords = {
            "wholesome": [
                "wholesome",
                "heartwarming",
                "温暖",
                "治愈",
                "猫",
                "cat",
                "猫咪",
                "正能量",
                "励志",
                "家人",
            ],
            "dank": [
                "dank",
                "shitpost",
                "梗",
                "抽象",
                "skibidi",
                "sigma",
                "wojak",
                "npc",
                "gigachad",
            ],
            "absurd": [
                "absurd",
                "超现实",
                "离谱",
                "捧哏",
                "整活",
                "发疯",
            ],
            "dark": [
                "dark",
                "阴暗",
                "末日",
                "恐怖",
                "doom",
                "creepy",
                "诡异",
            ],
            "satire": [
                "讽刺",
                "satire",
                "politics",
                "政治",
                "社会",
                "mock",
            ],
        }

        self.sentiment_keywords = {
            "positive": ["love", "喜欢", "感动", "治愈", "开心", "fun", "wholesome", "温暖"],
            "negative": ["悲伤", "绝望", "躺平", "愤怒", "angry", "dark", "负面", "讽刺"],
        }

    def classify_record(self, record: Dict) -> Dict:
        text = " ".join(
            [
                record.get("title", ""),
                record.get("summary", ""),
                record.get("origin", ""),
                " ".join(record.get("tags") or []),
            ]
        ).lower()
        tone = self._detect_tone(text)
        sentiment = self._detect_sentiment(text)
        return {
            "tone": tone or "neutral",
            "sentiment": sentiment or "neutral",
        }

    def _detect_tone(self, text: str) -> str | None:
        for tone, keywords in self.tone_keywords.items():
            if any(keyword.lower() in text for keyword in keywords):
                return tone
        return None

    def _detect_sentiment(self, text: str) -> str | None:
        for label, keywords in self.sentiment_keywords.items():
            if any(keyword.lower() in text for keyword in keywords):
                return label
        return None
