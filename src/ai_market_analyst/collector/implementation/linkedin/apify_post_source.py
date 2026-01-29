import os
from datetime import datetime
from typing import Any, Dict, List, Optional, Protocol

import httpx

from ai_market_analyst.collector.implementation.linkedin.post_source import LinkedInPost, LinkedInPostSource


class HttpClient(Protocol):
    async def post(self, url: str, json: Dict[str, Any], headers: Dict[str, str]) -> httpx.Response: ...
    async def get(self, url: str, headers: Dict[str, str]) -> httpx.Response: ...


class ApifyLinkedInPostSource(LinkedInPostSource):
    DEFAULT_ACTOR_ID = "Wpp1BZ6yGWjySadk3"
    BASE_URL = "https://api.apify.com/v2"

    def __init__(
        self,
        api_token: Optional[str] = None,
        actor_id: Optional[str] = None,
        http_client: Optional[HttpClient] = None,
        poll_interval_seconds: float = 5.0,
        max_poll_attempts: int = 120,
    ):
        self._api_token = api_token or os.getenv("APIFY_TOKEN")
        if not self._api_token:
            raise ValueError("APIFY_TOKEN is required")
        self._actor_id = actor_id or os.getenv("APIFY_ACTOR_ID", self.DEFAULT_ACTOR_ID)
        self._http_client = http_client
        self._poll_interval = poll_interval_seconds
        self._max_poll_attempts = max_poll_attempts

    async def fetch_posts(
        self,
        company_urls: List[str],
        scrape_until: Optional[datetime] = None,
        limit_per_source: Optional[int] = None,
        deep_scrape: bool = True,
    ) -> List[LinkedInPost]:
        if not company_urls:
            return []

        if self._http_client is not None:
            return await self._fetch_posts_with_client(
                self._http_client, company_urls, scrape_until, limit_per_source, deep_scrape
            )

        async with httpx.AsyncClient(timeout=60.0) as client:
            return await self._fetch_posts_with_client(
                client, company_urls, scrape_until, limit_per_source, deep_scrape
            )

    async def _fetch_posts_with_client(
        self,
        client: HttpClient,
        company_urls: List[str],
        scrape_until: Optional[datetime],
        limit_per_source: Optional[int],
        deep_scrape: bool,
    ) -> List[LinkedInPost]:
        run_id = await self._start_actor_run(
            client, company_urls, scrape_until, limit_per_source, deep_scrape
        )
        await self._wait_for_run(client, run_id)
        return await self._fetch_dataset_items(client, run_id)

    async def _start_actor_run(
        self,
        client: HttpClient,
        urls: List[str],
        scrape_until: Optional[datetime],
        limit_per_source: Optional[int],
        deep_scrape: bool,
    ) -> str:
        input_payload: Dict[str, Any] = {
            "urls": urls,
            "deepScrape": deep_scrape,
            "rawData": False,
        }
        if scrape_until is not None:
            input_payload["scrapeUntil"] = scrape_until.strftime("%Y-%m-%d")
        if limit_per_source is not None:
            input_payload["limitPerSource"] = limit_per_source

        url = f"{self.BASE_URL}/acts/{self._actor_id}/runs"
        headers = {"Authorization": f"Bearer {self._api_token}", "Content-Type": "application/json"}

        response = await client.post(url, json=input_payload, headers=headers)
        response.raise_for_status()
        data = response.json()
        return data["data"]["id"]

    async def _wait_for_run(self, client: HttpClient, run_id: str) -> None:
        import asyncio

        url = f"{self.BASE_URL}/actor-runs/{run_id}"
        headers = {"Authorization": f"Bearer {self._api_token}"}

        for _ in range(self._max_poll_attempts):
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            data = response.json()
            status = data["data"]["status"]
            if status in ("SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"):
                if status != "SUCCEEDED":
                    raise RuntimeError(f"Apify actor run failed with status: {status}")
                return
            await asyncio.sleep(self._poll_interval)
        raise TimeoutError("Apify actor run did not complete in time")

    async def _fetch_dataset_items(self, client: HttpClient, run_id: str) -> List[LinkedInPost]:
        url = f"{self.BASE_URL}/actor-runs/{run_id}/dataset/items"
        headers = {"Authorization": f"Bearer {self._api_token}"}

        response = await client.get(url, headers=headers)
        response.raise_for_status()
        items = response.json()
        return [self._parse_item(item) for item in items if item]

    def _parse_item(self, item: Dict[str, Any]) -> LinkedInPost:
        published_at = None
        raw_date = item.get("postedAt") or item.get("publishedAt") or item.get("date")
        if raw_date:
            try:
                published_at = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                pass

        likes = item.get("likesCount") or item.get("likes")
        if not isinstance(likes, int):
            likes = None

        comments = item.get("commentsCount") or item.get("comments")
        if not isinstance(comments, int):
            comments = None

        return LinkedInPost(
            url=item.get("postUrl") or item.get("url") or "",
            text=item.get("text") or item.get("content") or "",
            author_name=item.get("authorName") or item.get("author"),
            author_url=item.get("authorUrl") or item.get("authorProfileUrl"),
            published_at=published_at,
            likes=likes,
            comments=comments,
        )
