"""
Test script for the Collector module.

Prerequisites:
1. Install dependencies: pip install -e .
2. Set TAVILY_API_KEY in .env file
3. Provide an Agent implementation (or use the MockAgent below for basic testing)

Usage:
    python -m ai_market_analyst.collector.test_collector
"""

import asyncio
import os
from dotenv import load_dotenv

from ai_market_analyst.domain.interfaces.agent import Agent
from ai_market_analyst.domain.data.topic import Topic
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.company_info import CompanyInfo

from ai_market_analyst.collector import (
    TavilySearchClient,
    SourceFilter,
    QueryGenerator,
    RelevanceEvaluator,
    CollectorImpl,
)


class MockAgent(Agent):
    """Simple mock agent for testing - returns competitor-focused responses."""

    async def generate(self, user_prompt: str, system_prompt: str | None = None) -> str:
        if "competitive intelligence" in (system_prompt or "").lower() and "search query" in (system_prompt or "").lower():
            return '["OpenAI GPT-5 announcement 2024", "Anthropic Claude pricing update", "Google Gemini product launch"]'
        
        if "competitive intelligence" in (system_prompt or "").lower() and "relevance evaluator" in (system_prompt or "").lower():
            return """{
                "is_relevant": true,
                "tagline": "Competitor announces major product update with new pricing tier",
                "reason": "This represents a competitive threat - competitor is expanding market reach with aggressive pricing",
                "relevant_topics": ["Competitor Pricing", "Product Launch"]
            }"""
        
        return "{}"

    async def chat(self, messages: list[dict[str, str]]) -> str:
        return "{}"


async def test_search_client():
    """Test TavilySearchClient in isolation."""
    print("\n=== Testing TavilySearchClient ===")
    
    client = TavilySearchClient()
    results = await client.search("AI market trends 2024", max_results=3)
    
    print(f"Found {len(results)} results:")
    for r in results:
        print(f"  - {r.title[:60]}... ({r.url[:50]}...)")
    
    return len(results) > 0


async def test_source_filter():
    """Test SourceFilter in isolation."""
    print("\n=== Testing SourceFilter ===")
    
    from ai_market_analyst.collector.search_client import SearchResult
    
    filter = SourceFilter()
    
    test_results = [
        SearchResult(title="Good News", url="https://techcrunch.com/article", content="content", score=0.9),
        SearchResult(title="Social Media", url="https://twitter.com/post", content="content", score=0.8),
        SearchResult(title="Another Good", url="https://reuters.com/news", content="content", score=0.7),
    ]
    
    filtered = filter.filter(test_results)
    print(f"Input: {len(test_results)} results, Output: {len(filtered)} results")
    print(f"Filtered out: twitter.com (blocked domain)")
    
    return len(filtered) == 2


async def test_full_collector():
    """Test the full Collector pipeline."""
    print("\n=== Testing Full Collector Pipeline ===")
    
    agent = MockAgent()
    
    search_client = TavilySearchClient()
    source_filter = SourceFilter()
    query_generator = QueryGenerator(agent=agent, queries_per_topic=2)
    relevance_evaluator = RelevanceEvaluator(agent=agent)
    
    collector = CollectorImpl(
        search_client=search_client,
        query_generator=query_generator,
        source_filter=source_filter,
        relevance_evaluator=relevance_evaluator,
        max_results_per_query=3,
    )
    
    team_info = TeamInfoAggregate(
        topics=[Topic(name="AI Market Trends")],
        teams_by_topic={"AI Market Trends": ["team-1"]},
    )
    
    company_info = CompanyInfo(strategy="Focus on AI and machine learning solutions")
    
    print("Running collection...")
    result = await collector.collect(
        team_info_aggregate=team_info,
        company_info=company_info,
    )
    
    print(f"\nCollected {len(result.information)} relevant items:")
    for item in result.information[:5]:
        print(f"  - {item.tagline[:60]}...")
        print(f"    Source: {item.source[:50]}...")
        print(f"    Reason: {item.relevance_logic.reason[:60]}...")
        print()
    
    return len(result.information) > 0


async def main():
    load_dotenv()
    
    if not os.getenv("TAVILY_API_KEY"):
        print("ERROR: TAVILY_API_KEY not set in environment")
        print("Add it to your .env file: TAVILY_API_KEY=your_key_here")
        return
    
    print("=" * 50)
    print("Collector Module Tests")
    print("=" * 50)
    
    tests = [
        ("SourceFilter", test_source_filter),
        ("TavilySearchClient", test_search_client),
        ("Full Collector", test_full_collector),
    ]
    
    results = {}
    for name, test_fn in tests:
        try:
            results[name] = await test_fn()
            print(f"✓ {name}: PASSED" if results[name] else f"✗ {name}: FAILED")
        except Exception as e:
            results[name] = False
            print(f"✗ {name}: ERROR - {e}")
    
    print("\n" + "=" * 50)
    print("Summary:")
    passed = sum(1 for v in results.values() if v)
    print(f"  {passed}/{len(results)} tests passed")


if __name__ == "__main__":
    asyncio.run(main())
