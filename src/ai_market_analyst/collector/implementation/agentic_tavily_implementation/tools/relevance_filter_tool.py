from typing import List, Set
from urllib.parse import urlparse

from pydantic import BaseModel, Field

from ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.tavily_search_tool import (
    TavilySearchResult,
)


class RelevantResult(BaseModel):
    """A search result that has been evaluated as relevant."""
    title: str
    url: str
    content: str
    published_date: str | None = None
    tagline: str = Field(..., description="A concise summary of the competitor action")
    reason: str = Field(..., description="Explanation of the competitive implication")
    relevant_topics: List[str] = Field(default_factory=list, description="Topics this result is relevant to")


class RelevanceFilterInput(BaseModel):
    """Input schema for the Relevance Filter tool."""
    results: List[TavilySearchResult] = Field(..., description="Search results to filter")
    topic: str = Field(..., description="The strategic topic to evaluate relevance against")
    company_strategy: str | None = Field(default=None, description="Company strategy context")
    expert_guidelines: str | None = Field(default=None, description="Expert guidelines for filtering")


class RelevanceFilterOutput(BaseModel):
    """Output schema for the Relevance Filter tool."""
    relevant_results: List[RelevantResult]
    filtered_count: int
    original_count: int


class RelevanceFilterTool:
    """Tool for filtering search results based on relevance to competitive intelligence."""
    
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
    ):
        self._blocked_domains: Set[str] = set(blocked_domains) if blocked_domains else self.DEFAULT_BLOCKED_DOMAINS

    def _extract_domain(self, url: str) -> str:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        return domain

    def _is_blocked_domain(self, url: str) -> bool:
        domain = self._extract_domain(url)
        return any(domain.endswith(blocked) for blocked in self._blocked_domains)

    def filter_blocked_domains(self, results: List[TavilySearchResult]) -> List[TavilySearchResult]:
        """
        Filter out results from blocked domains.
        
        Args:
            results: List of search results to filter
            
        Returns:
            List of results not from blocked domains
        """
        return [r for r in results if not self._is_blocked_domain(r.url)]

    def deduplicate_by_url(
        self, 
        results: List[TavilySearchResult], 
        seen_urls: Set[str]
    ) -> List[TavilySearchResult]:
        """
        Remove duplicate results based on URL.
        
        Args:
            results: List of search results to deduplicate
            seen_urls: Set of URLs already seen
            
        Returns:
            List of unique results (also updates seen_urls in place)
        """
        unique_results = []
        for result in results:
            if result.url not in seen_urls:
                seen_urls.add(result.url)
                unique_results.append(result)
        return unique_results
