"""
Simple HTTP client wrapper for meme ingestion.

Encapsulates retries, headers, and proxy usage so each fetcher
does not need to duplicate networking boilerplate.
"""

from typing import Any, Dict, Optional

import requests


class HttpClient:
    """Thin wrapper around `requests` tailored for meme ingestion."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: int = 10,
        proxies: Optional[Dict[str, str]] = None,
        headers: Optional[Dict[str, str]] = None,
    ):
        self.base_url = base_url.rstrip("/") if base_url else None
        self.timeout = timeout
        self.proxies = proxies or {}
        self.session = requests.Session()
        self.session.headers.update(headers or {"User-Agent": "MemeRadarBot/1.0"})

    def _compose_url(self, path: str) -> str:
        if path.startswith("http"):
            return path
        if not self.base_url:
            raise ValueError("base_url is required when path is relative")
        return f"{self.base_url}/{path.lstrip('/')}"

    def get(self, path: str, params: Optional[Dict[str, Any]] = None) -> requests.Response:
        url = self._compose_url(path)
        return self.session.get(
            url,
            params=params,
            timeout=self.timeout,
            proxies=self.proxies or None,
        )

    def close(self) -> None:
        self.session.close()


def build_http_client(config: Dict[str, Any]) -> HttpClient:
    """
    Factory helper that understands the config layout defined in config.yaml.
    """
    headers = {}
    auth = config.get("auth") or {}
    if "api_key" in auth:
        headers["Authorization"] = f"Bearer {auth['api_key']}"
    if "user_agent" in auth:
        headers["User-Agent"] = auth["user_agent"]
    return HttpClient(
        base_url=config.get("endpoint"),
        timeout=config.get("timeout", 15),
        headers=headers,
    )
