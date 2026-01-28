import logging
import os
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Set

from pydantic import BaseModel, Field

from ai_market_analyst.collector.linkedin.apify_post_source import ApifyLinkedInPostSource
from ai_market_analyst.collector.linkedin.company_url_resolver import LinkedInCompanyUrlResolver
from ai_market_analyst.collector.linkedin.post_source import LinkedInPostSource
from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.tavily_search_client import TavilySearchClient

logger = logging.getLogger(__name__)


class LinkedInSearchResult(BaseModel):
    """A single LinkedIn post result."""
    title: str
    url: str
    content: str
    author: Optional[str] = None
    published_date: Optional[str] = None


class LinkedInSearchOutput(BaseModel):
    """Output schema for the LinkedIn Search tool."""
    results: List[LinkedInSearchResult]
    company_name: str
    company_url: Optional[str] = None
    error: Optional[str] = None


class LinkedInSearchTool:
    """
    Tool for searching LinkedIn posts from competitor company pages.
    
    Uses Tavily to resolve company names to LinkedIn URLs, then Apify to scrape posts.
    """

    def __init__(
        self,
        days_back: int = 7,
        limit_per_source: int = 10,
        deep_scrape: bool = False,
        post_source: Optional[LinkedInPostSource] = None,
        url_resolver: Optional[LinkedInCompanyUrlResolver] = None,
    ):
        self._days_back = days_back
        self._limit_per_source = limit_per_source
        self._deep_scrape = deep_scrape
        self._seen_urls: Set[str] = set()
        self._url_cache: dict[str, Optional[str]] = {}
        
        self._post_source = post_source
        self._url_resolver = url_resolver

    def _get_post_source(self) -> LinkedInPostSource:
        if self._post_source is None:
            self._post_source = ApifyLinkedInPostSource()
        return self._post_source

    def _get_url_resolver(self) -> LinkedInCompanyUrlResolver:
        if self._url_resolver is None:
            search_client = TavilySearchClient(days_back=30)
            self._url_resolver = LinkedInCompanyUrlResolver(search_client=search_client)
        return self._url_resolver

    def clear_seen_urls(self) -> None:
        """Clear the set of seen URLs."""
        self._seen_urls.clear()

    async def search(self, company_name: str, max_results: int = 5) -> LinkedInSearchOutput:
        """
        Search for recent LinkedIn posts from a competitor company.
        
        Args:
            company_name: The name of the competitor company to search for
            max_results: Maximum number of posts to return
            
        Returns:
            LinkedInSearchOutput containing posts from the company's LinkedIn page
        """
        company_name = (company_name or "").strip()
        if not company_name:
            return LinkedInSearchOutput(
                results=[],
                company_name=company_name,
                error="Company name is required",
            )

        try:
            company_url = await self._resolve_company_url(company_name)
            if not company_url:
                return LinkedInSearchOutput(
                    results=[],
                    company_name=company_name,
                    error=f"Could not find LinkedIn company page for '{company_name}'",
                )

            scrape_until = datetime.now(timezone.utc) - timedelta(days=self._days_back)
            
            post_source = self._get_post_source()
            posts = await post_source.fetch_posts(
                company_urls=[company_url],
                scrape_until=scrape_until,
                limit_per_source=min(max_results, self._limit_per_source),
                deep_scrape=self._deep_scrape,
            )

            results: List[LinkedInSearchResult] = []
            for post in posts:
                if post.url in self._seen_urls:
                    continue
                self._seen_urls.add(post.url)

                published_date = None
                if post.published_at:
                    published_date = post.published_at.strftime("%Y-%m-%d")

                title = self._build_title(post.author_name, post.text)

                results.append(LinkedInSearchResult(
                    title=title,
                    url=post.url,
                    content=post.text,
                    author=post.author_name,
                    published_date=published_date,
                ))

                if len(results) >= max_results:
                    break

            logger.info(f"LinkedIn search for '{company_name}': found {len(results)} posts")

            return LinkedInSearchOutput(
                results=results,
                company_name=company_name,
                company_url=company_url,
            )

        except Exception as e:
            logger.error(f"LinkedIn search failed for '{company_name}': {e}", exc_info=True)
            return LinkedInSearchOutput(
                results=[],
                company_name=company_name,
                error=str(e),
            )

    async def _resolve_company_url(self, company_name: str) -> Optional[str]:
        """Resolve company name to LinkedIn URL, with caching."""
        if company_name in self._url_cache:
            return self._url_cache[company_name]

        resolver = self._get_url_resolver()
        url = await resolver.resolve(company_name)
        self._url_cache[company_name] = url
        return url

    def _build_title(self, author_name: Optional[str], text: str) -> str:
        prefix = author_name or "LinkedIn Post"
        snippet = (text or "")[:80].replace("\n", " ").strip()
        if len(text or "") > 80:
            snippet += "..."
        return f"{prefix}: {snippet}" if snippet else prefix
