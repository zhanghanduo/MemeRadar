"""
Chinese meme query tools for MCP.
"""

from __future__ import annotations

from typing import List, Optional

from ..services.meme_service import MemeDataService
from ..utils.validators import (
    validate_limit,
    validate_keyword,
    validate_meme_sources,
)
from ..utils.errors import MCPError


class MemeCNTools:
    """Expose CN meme dataset via MCP tools."""

    def __init__(self, project_root: str = None):
        self.service = MemeDataService(project_root)

    def get_latest_cn_memes(
        self,
        limit: Optional[int] = None,
        sources: Optional[List[str]] = None,
    ):
        try:
            limit_val = validate_limit(limit, default=50)
            source_ids = validate_meme_sources(sources)
            result = self.service.get_latest_memes(
                language="zh",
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

    def search_cn_memes(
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
                language="zh",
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
