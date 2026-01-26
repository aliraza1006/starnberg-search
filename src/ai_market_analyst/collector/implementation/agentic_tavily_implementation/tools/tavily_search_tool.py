import os
from typing import List

from tavily import AsyncTavilyClient
from pydantic import BaseModel, Field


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


class TavilySearchTool:
    """Tool for searching news articles using the Tavily API."""
    
    def __init__(
        self,
        api_key: str | None = None,
        days_back: int = 7,
    ):
        self._api_key = api_key or os.getenv("TAVILY_API_KEY")
        if not self._api_key:
            raise ValueError("TAVILY_API_KEY is required")
        self._client = AsyncTavilyClient(api_key=self._api_key)
        self._days_back = days_back

    async def search(self, query: str, max_results: int = 10) -> TavilySearchOutput:
        """
        Search for news articles using the Tavily API.
        
        Args:
            query: The search query to execute
            max_results: Maximum number of results to return
            
        Returns:
            TavilySearchOutput containing the search results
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
        for item in response.get("results", []):
            results.append(
                TavilySearchResult(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    content=item.get("content", ""),
                    published_date=item.get("published_date"),
                    score=item.get("score", 0.0),
                )
            )

        return TavilySearchOutput(results=results, query=query)
