"""
Abstract interface for LinkedIn search tools.

This allows swapping out implementations (e.g., Apify, Phantom, etc.) without
changing the collector or agent code.
"""
from abc import ABC, abstractmethod
from typing import List, Optional

from pydantic import BaseModel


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


class LinkedInSearchToolInterface(ABC):
    """
    Abstract interface for LinkedIn search tools.
    
    Implementations must provide the `search` method that takes a company name
    and returns LinkedIn posts from that company's page.
    """

    @abstractmethod
    async def search(self, company_name: str, max_results: int = 5) -> LinkedInSearchOutput:
        """
        Search for recent LinkedIn posts from a competitor company.
        
        Args:
            company_name: The name of the competitor company to search for
            max_results: Maximum number of posts to return
            
        Returns:
            LinkedInSearchOutput containing posts from the company's LinkedIn page
        """
        pass

    @abstractmethod
    def clear_seen_urls(self) -> None:
        """Clear the set of seen URLs to allow re-fetching."""
        pass
