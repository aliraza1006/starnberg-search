import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock

from ai_market_analyst.collector.implementation.linkedin.post_source import LinkedInPost
from ai_market_analyst.collector.implementation.linkedin.linkedin_post_collector import (
    LinkedInPostCollector,
    parse_competitor_names_from_guidelines,
)


class FakePostSource:
    def __init__(self, posts=None):
        self._posts = posts or []
        self.fetch_calls = []

    async def fetch_posts(self, company_urls, scrape_until=None, limit_per_source=None, deep_scrape=True):
        self.fetch_calls.append({
            "company_urls": company_urls,
            "scrape_until": scrape_until,
            "limit_per_source": limit_per_source,
            "deep_scrape": deep_scrape,
        })
        return self._posts


class FakeUrlResolver:
    def __init__(self, url_map=None):
        self._url_map = url_map or {}
        self.resolve_calls = []

    async def resolve(self, competitor_name):
        self.resolve_calls.append(competitor_name)
        return self._url_map.get(competitor_name)


@pytest.mark.asyncio
async def test_collect_for_competitors_empty_list_returns_empty():
    collector = LinkedInPostCollector(
        post_source=FakePostSource(),
        url_resolver=FakeUrlResolver(),
    )
    results = await collector.collect_for_competitors([])
    assert results == []


@pytest.mark.asyncio
async def test_collect_for_competitors_resolves_urls_and_fetches_posts():
    posts = [
        LinkedInPost(
            url="https://linkedin.com/post/1",
            text="Exciting news from Acme!",
            author_name="Acme Inc",
            published_at=datetime(2026, 1, 20, tzinfo=timezone.utc),
        )
    ]
    post_source = FakePostSource(posts=posts)
    url_resolver = FakeUrlResolver(url_map={
        "Acme": "https://www.linkedin.com/company/acme/",
        "BigCorp": "https://www.linkedin.com/company/bigcorp/",
    })

    collector = LinkedInPostCollector(
        post_source=post_source,
        url_resolver=url_resolver,
        days_back=7,
        limit_per_source=10,
        deep_scrape=True,
    )

    results = await collector.collect_for_competitors(["Acme", "BigCorp", "Unknown"])

    assert url_resolver.resolve_calls == ["Acme", "BigCorp", "Unknown"]

    assert len(post_source.fetch_calls) == 1
    call = post_source.fetch_calls[0]
    assert set(call["company_urls"]) == {
        "https://www.linkedin.com/company/acme/",
        "https://www.linkedin.com/company/bigcorp/",
    }
    assert call["limit_per_source"] == 10
    assert call["deep_scrape"] is True

    assert len(results) == 1
    assert results[0].url == "https://linkedin.com/post/1"
    assert results[0].content == "Exciting news from Acme!"


@pytest.mark.asyncio
async def test_collect_for_competitors_returns_empty_when_no_urls_resolved():
    collector = LinkedInPostCollector(
        post_source=FakePostSource(),
        url_resolver=FakeUrlResolver(url_map={}),
    )

    results = await collector.collect_for_competitors(["Unknown1", "Unknown2"])

    assert results == []


class TestParseCompetitorNamesFromGuidelines:
    def test_parses_bullet_list(self):
        guidelines = """Track competitor news/updates for:
- Quantive (acquired by WorkBoard)
- WorkBoard
- Betterworks
- Microsoft Viva Goals
"""
        names = parse_competitor_names_from_guidelines(guidelines)
        assert names == ["Quantive", "WorkBoard", "Betterworks", "Microsoft Viva Goals"]

    def test_returns_empty_for_empty_string(self):
        assert parse_competitor_names_from_guidelines("") == []

    def test_returns_empty_for_no_bullets(self):
        guidelines = "Some text without bullet points"
        assert parse_competitor_names_from_guidelines(guidelines) == []

    def test_strips_parenthetical_notes(self):
        guidelines = "- Acme (note about acme)\n- BigCorp"
        names = parse_competitor_names_from_guidelines(guidelines)
        assert names == ["Acme", "BigCorp"]
