import logging
import re
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from ai_market_analyst.collector.domain.search_client import SearchResult
from ai_market_analyst.collector.implementation.linkedin.company_url_resolver import LinkedInCompanyUrlResolver
from ai_market_analyst.collector.implementation.linkedin.post_source import LinkedInPostSource
from ai_market_analyst.collector.implementation.linkedin.post_to_search_result_adapter import convert_posts_to_search_results

logger = logging.getLogger(__name__)


class LinkedInPostCollector:
    def __init__(
        self,
        post_source: LinkedInPostSource,
        url_resolver: LinkedInCompanyUrlResolver,
        days_back: int = 7,
        limit_per_source: Optional[int] = None,
        deep_scrape: bool = True,
    ):
        self._post_source = post_source
        self._url_resolver = url_resolver
        self._days_back = days_back
        self._limit_per_source = limit_per_source
        self._deep_scrape = deep_scrape

    async def collect_for_competitors(
        self,
        competitor_names: List[str],
    ) -> List[SearchResult]:
        if not competitor_names:
            return []

        company_urls = await self._resolve_company_urls(competitor_names)
        if not company_urls:
            logger.warning("No LinkedIn company URLs resolved for any competitor")
            return []

        scrape_until = datetime.now(timezone.utc) - timedelta(days=self._days_back)

        posts = await self._post_source.fetch_posts(
            company_urls=company_urls,
            scrape_until=scrape_until,
            limit_per_source=self._limit_per_source,
            deep_scrape=self._deep_scrape,
        )

        logger.info(f"Fetched {len(posts)} LinkedIn posts from {len(company_urls)} companies")

        return convert_posts_to_search_results(posts)

    async def _resolve_company_urls(self, competitor_names: List[str]) -> List[str]:
        urls = []
        for name in competitor_names:
            try:
                url = await self._url_resolver.resolve(name)
                if url:
                    urls.append(url)
                    logger.debug(f"Resolved LinkedIn URL for '{name}': {url}")
                else:
                    logger.warning(f"Could not resolve LinkedIn company URL for '{name}'")
            except Exception as e:
                logger.error(f"Error resolving LinkedIn URL for '{name}': {e}")
        return urls


def parse_competitor_names_from_guidelines(guidelines: str) -> List[str]:
    if not guidelines:
        return []

    competitors = []
    for line in guidelines.splitlines():
        line = line.strip()
        if line.startswith("- "):
            name = line[2:].strip()
            name = re.sub(r"\s*\([^)]*\)\s*$", "", name).strip()
            if name:
                competitors.append(name)
    return competitors
