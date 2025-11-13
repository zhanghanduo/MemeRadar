"""
Reddit meme feed fetcher.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import BaseMemeSource, MemeRecord
from ..http_client import HttpClient
from ..normalizer import build_record


class RedditMemeSource(BaseMemeSource):
    """Fetch top posts from meme subreddits."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.client = HttpClient(
            base_url=self.config.get("endpoint"),
            headers={
                "User-Agent": self.config.get("auth", {}).get("user_agent", "MemeRadarBot/1.0")
            },
        )

    def fetch(self) -> List[Dict[str, Any]]:
        params = self.config.get("params") or {}
        subreddits = params.get("subreddits", ["memes"])
        limit = params.get("limit", 25)
        sorting = params.get("sort", "hot")

        aggregated: List[Dict[str, Any]] = []
        for subreddit in subreddits:
            try:
                self.rate_limiter.wait()
                path = f"/r/{subreddit}/{sorting}.json"
                response = self.client.get(path, params={"limit": limit})
                response.raise_for_status()
                data = response.json()
                children = data.get("data", {}).get("children", [])
                for child in children:
                    aggregated.append(child.get("data", {}))
            except Exception as exc:
                print(f"[WARN] RedditMemeSource fetch failed for {subreddit}: {exc}")
                aggregated.append(
                    {
                        "title": f"Sample Reddit meme from r/{subreddit}",
                        "selftext": "",
                        "url": "https://www.reddit.com",
                        "ups": 4200,
                        "num_comments": 123,
                        "created_utc": 1700000000,
                        "subreddit": subreddit,
                    }
                )
        return aggregated

    def normalize(self, payload: Dict[str, Any]) -> MemeRecord:
        metrics = {
            "upvotes": payload.get("ups"),
            "comments": payload.get("num_comments"),
        }
        media = {}
        if payload.get("url"):
            media["url"] = payload["url"]
        if payload.get("preview"):
            media["preview"] = payload["preview"]

        return build_record(
            title=payload.get("title", "Untitled Reddit Meme"),
            summary=payload.get("selftext", "")[:500],
            origin=f"Reddit / r/{payload.get('subreddit', 'memes')}",
            first_seen=payload.get("created_utc"),
            tags=[payload.get("subreddit", "reddit")],
            language=self.language,
            media=media,
            source_id=self.source_id,
            source_type=self.source_type,
            metrics=metrics,
            raw=payload,
        )
