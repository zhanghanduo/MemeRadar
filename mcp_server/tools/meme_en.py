"""
English meme tools for MCP.
"""

from __future__ import annotations

from typing import List, Optional

from ..services.meme_service import MemeDataService
from ..services.meme_analytics import MemeAnalyticsService
from ..utils.validators import (
    validate_limit,
    validate_keyword,
    validate_meme_sources,
    validate_meme_language,
)
from ..utils.errors import MCPError


class MemeENTools:
    """Expose EN meme dataset via MCP tools."""

    def __init__(self, project_root: str = None):
        self.service = MemeDataService(project_root)
        self.analytics = MemeAnalyticsService(project_root)

    def get_latest_en_memes(
        self,
        limit: Optional[int] = None,
        sources: Optional[List[str]] = None,
    ):
        try:
            limit_val = validate_limit(limit, default=50)
            source_ids = validate_meme_sources(sources)
            result = self.service.get_latest_memes(
                language="en",
                limit=limit_val,
                sources=source_ids,
            )
            result["success"] = True
            return result
        except MCPError as e:
            return {"success": False, "error": e.to_dict()}
        except Exception as e:
            return {
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": str(e),
                },
            }

    def search_en_memes(
        self,
        keyword: str,
        days: int = 3,
        limit: Optional[int] = None,
        sources: Optional[List[str]] = None,
    ):
        try:
            keyword_val = validate_keyword(keyword)
            limit_val = validate_limit(limit, default=50)
            source_ids = validate_meme_sources(sources)
            days_val = max(1, min(days, 30))
            result = self.service.search_memes_by_keyword(
                keyword=keyword_val,
                language="en",
                days=days_val,
                limit=limit_val,
                sources=source_ids,
            )
            result["success"] = True
            return result
        except MCPError as e:
            return {"success": False, "error": e.to_dict()}
        except Exception as e:
            return {
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": str(e),
                },
            }

    def analyze_en_meme_trend(
        self,
        keyword: Optional[str] = None,
        days: int = 7,
        top_n: int = 10,
        sources: Optional[List[str]] = None,
    ):
        try:
            source_ids = validate_meme_sources(sources)
            days_val = max(1, min(days, 30))
            result = self.analytics.analyze_trend(
                language="en",
                keyword=keyword,
                days=days_val,
                top_n=top_n,
                sources=source_ids,
            )
            return result
        except MCPError as e:
            return {"success": False, "error": e.to_dict()}
        except Exception as e:
            return {
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": str(e),
                },
            }
