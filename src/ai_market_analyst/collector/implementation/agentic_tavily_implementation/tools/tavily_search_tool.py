import os
from typing import List, Set
from urllib.parse import urlparse

from pydantic import BaseModel, Field
from tavily import AsyncTavilyClient


class TavilySearchResult(BaseModel):
    """A single search result from Tavily."""
    title: str
    url: str
    content: str
    published_date: str | None = None
    score: float = 0.0


class TavilySearchInput(BaseModel):
    """Input schema for the Tavily Search tool."""
    query: str = Field(..., description="The search query to execute")
    max_results: int = Field(default=10, description="Maximum number of results to return")


class TavilySearchOutput(BaseModel):
    """Output schema for the Tavily Search tool."""
    results: List[TavilySearchResult]
    query: str
    filtered_count: int = Field(default=0, description="Number of results filtered out")
    duplicate_count: int = Field(default=0, description="Number of duplicate results removed")


class TavilySearchTool:
    """
    Tool for searching news articles using the Tavily API.
    
    Includes built-in filtering for blocked domains and deduplication.
    """
    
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
        api_key: str | None = None,
        days_back: int = 7,
        blocked_domains: List[str] | None = None,
        seen_urls: Set[str] | None = None,
    ):
        self._api_key = api_key or os.getenv("TAVILY_API_KEY")
        if not self._api_key:
            raise ValueError("TAVILY_API_KEY is required")
        self._client = AsyncTavilyClient(api_key=self._api_key)
        self._days_back = days_back
        self._blocked_domains: Set[str] = set(blocked_domains) if blocked_domains else self.DEFAULT_BLOCKED_DOMAINS
        self._seen_urls: Set[str] = seen_urls if seen_urls is not None else set()

    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL, stripping www prefix."""
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        return domain

    def _is_blocked_domain(self, url: str) -> bool:
        """Check if URL is from a blocked domain."""
        domain = self._extract_domain(url)
        return any(domain.endswith(blocked) for blocked in self._blocked_domains)

    def _is_duplicate(self, url: str) -> bool:
        """Check if URL has already been seen."""
        return url in self._seen_urls

    def clear_seen_urls(self) -> None:
        """Clear the set of seen URLs."""
        self._seen_urls.clear()

    async def search(self, query: str, max_results: int = 10) -> TavilySearchOutput:
        """
        Search for news articles using the Tavily API.
        
        Results are automatically filtered to remove:
        - Blocked domains (social media, etc.)
        - Duplicate URLs from previous searches
        
        Args:
            query: The search query to execute
            max_results: Maximum number of results to return
            
        Returns:
            TavilySearchOutput containing filtered, deduplicated search results
        """
        response = await self._client.search(
            query=query,
            search_depth="advanced",
            max_results=max_results,
            include_answer=False,
            topic="news",
            days=self._days_back,
        )

        results: List[TavilySearchResult] = []
        filtered_count = 0
        duplicate_count = 0
        
        for item in response.get("results", []):
            url = item.get("url", "")
            
            # Filter blocked domains
            if self._is_blocked_domain(url):
                filtered_count += 1
                continue
            
            # Filter duplicates
            if self._is_duplicate(url):
                duplicate_count += 1
                continue
            
            # Mark URL as seen
            self._seen_urls.add(url)
            
            if item.get("score", 0.0) < 0.5:
                filtered_count += 1
                continue

            results.append(
                TavilySearchResult(
                    title=item.get("title", ""),
                    url=url,
                    content=item.get("content", ""),
                    published_date=item.get("published_date"),
                    score=item.get("score", 0.0),
                )
            )

        return TavilySearchOutput(
            results=results, 
            query=query,
            filtered_count=filtered_count,
            duplicate_count=duplicate_count,
        )
