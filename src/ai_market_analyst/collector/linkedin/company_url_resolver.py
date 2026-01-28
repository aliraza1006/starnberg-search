import re
from typing import Optional
from urllib.parse import urlparse, urlunparse

from ai_market_analyst.collector.domain.search_client import SearchClient


class LinkedInCompanyUrlResolver:
    def __init__(self, search_client: SearchClient):
        self._search_client = search_client

    async def resolve(self, competitor_name: str, max_results: int = 5) -> Optional[str]:
        competitor_name = (competitor_name or "").strip()
        if not competitor_name:
            return None

        queries = [
            f'site:linkedin.com/company "{competitor_name}"',
            f"{competitor_name} linkedin company",
        ]

        for query in queries:
            results = await self._search_client.search(query=query, max_results=max_results)
            for result in results:
                candidate = self._normalize_company_url(result.url)
                if candidate is not None:
                    return candidate

        return None

    def _normalize_company_url(self, url: str) -> Optional[str]:
        if not url:
            return None

        parsed = urlparse(url)
        host = (parsed.netloc or "").lower()
        if host.endswith("linkedin.com") is False:
            return None

        path = parsed.path or ""

        match = re.match(r"^/company/([^/]+)/?\Z", path)
        if not match:
            return None

        slug = match.group(1)
        normalized = parsed._replace(
            scheme="https",
            netloc="www.linkedin.com",
            path=f"/company/{slug}/",
            params="",
            query="",
            fragment="",
        )
        return urlunparse(normalized)
