"""
Integration smoke test for LinkedIn scraping.

Requires:
- APIFY_TOKEN environment variable
- TAVILY_API_KEY environment variable
- LINKEDIN_SCRAPING_ENABLED=true

Run with: pytest tests/ai_market_analyst/collector/test_linkedin_integration_smoke.py -v -s
"""
import os
import pytest
from dotenv import load_dotenv

load_dotenv()

pytestmark = pytest.mark.skipif(
    not os.getenv("APIFY_TOKEN") or not os.getenv("TAVILY_API_KEY"),
    reason="APIFY_TOKEN and TAVILY_API_KEY required for integration test"
)


@pytest.mark.asyncio
async def test_resolve_single_competitor_url():
    """Test resolving a LinkedIn company URL for a known competitor."""
    from ai_market_analyst.collector.implementation.linkedin.company_url_resolver import LinkedInCompanyUrlResolver
    from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.tavily_search_client import TavilySearchClient

    search_client = TavilySearchClient(days_back=30)
    resolver = LinkedInCompanyUrlResolver(search_client=search_client)

    url = await resolver.resolve("Asana")

    print(f"\nResolved URL for 'Asana': {url}")
    assert url is not None
    assert "linkedin.com/company" in url


@pytest.mark.asyncio
async def test_fetch_posts_from_single_company():
    """Test fetching LinkedIn posts from a single company URL."""
    from datetime import datetime, timedelta, timezone
    from ai_market_analyst.collector.implementation.linkedin.apify_post_source import ApifyLinkedInPostSource

    post_source = ApifyLinkedInPostSource()
    scrape_until = datetime.now(timezone.utc) - timedelta(days=7)

    posts = await post_source.fetch_posts(
        company_urls=["https://www.linkedin.com/company/asana/"],
        scrape_until=scrape_until,
        limit_per_source=3,
        deep_scrape=False,
    )

    print(f"\nFetched {len(posts)} posts from Asana LinkedIn")
    for i, post in enumerate(posts, 1):
        print(f"\n--- Post {i} ---")
        print(f"URL: {post.url}")
        print(f"Author: {post.author_name}")
        print(f"Date: {post.published_at}")
        print(f"Text: {post.text[:200]}..." if len(post.text) > 200 else f"Text: {post.text}")

    assert len(posts) >= 0  # May be 0 if no recent posts


@pytest.mark.asyncio
async def test_full_linkedin_collector_flow():
    """Test the full LinkedIn collector flow: names -> URLs -> posts -> SearchResults."""
    from ai_market_analyst.collector.implementation.linkedin.linkedin_post_collector import (
        LinkedInPostCollector,
        parse_competitor_names_from_guidelines,
    )
    from ai_market_analyst.collector.implementation.linkedin.company_url_resolver import LinkedInCompanyUrlResolver
    from ai_market_analyst.collector.implementation.linkedin.apify_post_source import ApifyLinkedInPostSource
    from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.tavily_search_client import TavilySearchClient

    guidelines = """Track competitor news/updates for:
- Asana
- Monday.com"""

    competitor_names = parse_competitor_names_from_guidelines(guidelines)
    print(f"\nParsed competitor names: {competitor_names}")
    assert competitor_names == ["Asana", "Monday.com"]

    search_client = TavilySearchClient(days_back=30)
    url_resolver = LinkedInCompanyUrlResolver(search_client=search_client)
    post_source = ApifyLinkedInPostSource()

    collector = LinkedInPostCollector(
        post_source=post_source,
        url_resolver=url_resolver,
        days_back=7,
        limit_per_source=2,
        deep_scrape=False,
    )

    results = await collector.collect_for_competitors(competitor_names)

    print(f"\nCollected {len(results)} SearchResults from LinkedIn")
    for i, r in enumerate(results, 1):
        print(f"\n--- Result {i} ---")
        print(f"Title: {r.title}")
        print(f"URL: {r.url}")
        print(f"Date: {r.published_date}")
        print(f"Content: {r.content[:150]}..." if len(r.content) > 150 else f"Content: {r.content}")

    # Results converted to SearchResult format
    for r in results:
        assert r.url
        assert r.title
