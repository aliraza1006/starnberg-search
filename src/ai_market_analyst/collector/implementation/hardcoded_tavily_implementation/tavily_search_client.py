import os
from typing import List
from datetime import datetime, timedelta

from tavily import AsyncTavilyClient

from ai_market_analyst.collector.domain.search_client import SearchClient, SearchResult


class TavilySearchClient(SearchClient):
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

    async def search(self, query: str, max_results: int = 10) -> List[SearchResult]:
        response = await self._client.search(
            query=query,
            search_depth="advanced",
            max_results=max_results,
            include_answer=False,
            topic="news",
            days=self._days_back,
        )

        results: List[SearchResult] = []
        for item in response.get("results", []):
            results.append(
                SearchResult(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    content=item.get("content", ""),
                    published_date=item.get("published_date"),
                    score=item.get("score", 0.0),
                )
            )

        return results
