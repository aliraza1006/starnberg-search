from typing import List, Set
from urllib.parse import urlparse

from ai_market_analyst.collector.domain.search_client import SearchResult


class SourceFilter:
    DEFAULT_BLOCKED_DOMAINS: Set[str] = {
        "pinterest.com",
        "facebook.com",
        "twitter.com",
        "instagram.com",
        "tiktok.com",
        "reddit.com",
        "quora.com",
        "medium.com",
        "linkedin.com",
    }

    def __init__(
        self,
        blocked_domains: List[str] | None = None,
        allowed_domains: List[str] | None = None,
    ):
        self._blocked_domains: Set[str] = set(blocked_domains) if blocked_domains else self.DEFAULT_BLOCKED_DOMAINS
        self._allowed_domains: Set[str] | None = set(allowed_domains) if allowed_domains else None

    def _extract_domain(self, url: str) -> str:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        return domain

    def _is_allowed(self, url: str) -> bool:
        domain = self._extract_domain(url)

        if self._allowed_domains is not None:
            return any(domain.endswith(allowed) for allowed in self._allowed_domains)

        return not any(domain.endswith(blocked) for blocked in self._blocked_domains)

    def filter(self, results: List[SearchResult]) -> List[SearchResult]:
        return [r for r in results if self._is_allowed(r.url)]
