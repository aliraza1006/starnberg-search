import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

from ai_market_analyst.collector.implementation.linkedin.apify_post_source import ApifyLinkedInPostSource
from ai_market_analyst.collector.implementation.linkedin.post_source import LinkedInPost


class FakeHttpClient:
    def __init__(self):
        self.post_responses = []
        self.get_responses = []
        self.post_calls = []
        self.get_calls = []

    def add_post_response(self, json_data, status_code=200):
        resp = MagicMock()
        resp.json.return_value = json_data
        resp.status_code = status_code
        resp.raise_for_status = MagicMock()
        self.post_responses.append(resp)

    def add_get_response(self, json_data, status_code=200):
        resp = MagicMock()
        resp.json.return_value = json_data
        resp.status_code = status_code
        resp.raise_for_status = MagicMock()
        self.get_responses.append(resp)

    async def post(self, url, json, headers):
        self.post_calls.append((url, json, headers))
        return self.post_responses.pop(0)

    async def get(self, url, headers):
        self.get_calls.append((url, headers))
        return self.get_responses.pop(0)


@pytest.mark.asyncio
async def test_fetch_posts_returns_empty_list_for_empty_urls():
    source = ApifyLinkedInPostSource(api_token="test-token", http_client=FakeHttpClient())
    posts = await source.fetch_posts(company_urls=[])
    assert posts == []


@pytest.mark.asyncio
async def test_fetch_posts_starts_run_waits_and_fetches_items():
    http = FakeHttpClient()
    http.add_post_response({"data": {"id": "run-123"}})
    http.add_get_response({"data": {"status": "SUCCEEDED"}})
    http.add_get_response([
        {
            "postUrl": "https://linkedin.com/post/1",
            "text": "Hello world",
            "authorName": "Acme Inc",
            "postedAt": "2026-01-20T10:00:00Z",
            "likesCount": 42,
            "commentsCount": 5,
        }
    ])

    source = ApifyLinkedInPostSource(
        api_token="test-token",
        actor_id="test-actor",
        http_client=http,
        poll_interval_seconds=0,
    )

    posts = await source.fetch_posts(
        company_urls=["https://www.linkedin.com/company/acme/"],
        scrape_until=datetime(2026, 1, 15, tzinfo=timezone.utc),
        limit_per_source=10,
        deep_scrape=True,
    )

    assert len(posts) == 1
    assert posts[0].url == "https://linkedin.com/post/1"
    assert posts[0].text == "Hello world"
    assert posts[0].author_name == "Acme Inc"
    assert posts[0].likes == 42
    assert posts[0].comments == 5

    assert len(http.post_calls) == 1
    _, payload, _ = http.post_calls[0]
    assert payload["urls"] == ["https://www.linkedin.com/company/acme/"]
    assert payload["scrapeUntil"] == "2026-01-15"
    assert payload["limitPerSource"] == 10
    assert payload["deepScrape"] is True


@pytest.mark.asyncio
async def test_fetch_posts_raises_on_failed_run():
    http = FakeHttpClient()
    http.add_post_response({"data": {"id": "run-456"}})
    http.add_get_response({"data": {"status": "FAILED"}})

    source = ApifyLinkedInPostSource(
        api_token="test-token",
        http_client=http,
        poll_interval_seconds=0,
    )

    with pytest.raises(RuntimeError, match="failed with status: FAILED"):
        await source.fetch_posts(company_urls=["https://www.linkedin.com/company/test/"])


@pytest.mark.asyncio
async def test_fetch_posts_polls_until_succeeded():
    http = FakeHttpClient()
    http.add_post_response({"data": {"id": "run-789"}})
    http.add_get_response({"data": {"status": "RUNNING"}})
    http.add_get_response({"data": {"status": "RUNNING"}})
    http.add_get_response({"data": {"status": "SUCCEEDED"}})
    http.add_get_response([])

    source = ApifyLinkedInPostSource(
        api_token="test-token",
        http_client=http,
        poll_interval_seconds=0,
    )

    posts = await source.fetch_posts(company_urls=["https://www.linkedin.com/company/test/"])

    assert posts == []
    assert len(http.get_calls) == 4


def test_init_raises_without_token():
    with pytest.raises(ValueError, match="APIFY_TOKEN is required"):
        ApifyLinkedInPostSource(api_token=None)
