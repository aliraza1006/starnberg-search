"""
Test script for the Collector module.

Prerequisites:
1. Install dependencies: pip install -e .
2. Set TAVILY_API_KEY and AZURE_OPENAI_API_KEY/AZURE_OPENAI_ENDPOINT in .env file

Usage:
    python -m ai_market_analyst.collector.test_collector
"""

import asyncio
import os
from dotenv import load_dotenv

from ai_market_analyst.domain.data.topic import Topic
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.company_info import CompanyInfo

from ai_market_analyst.collector import (
    TavilySearchClient,
    SourceFilter,
    QueryGenerator,
    RelevanceEvaluator,
    CollectorImpl,
    AgnoAgent,
)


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
    """Test the full Collector pipeline with real AgnoAgent (Azure OpenAI)."""
    print("\n=== Testing Full Collector Pipeline (Agno Agent) ===")
    
    if not os.getenv("AZURE_OPENAI_API_KEY") or not os.getenv("AZURE_OPENAI_ENDPOINT"):
        print("  Skipping: AZURE_OPENAI_API_KEY or AZURE_OPENAI_ENDPOINT not set")
        return None
    
    agent = AgnoAgent()
    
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
        topics=[Topic(name="OpenAI competitor moves")],
        teams_by_topic={"OpenAI competitor moves": ["team-1"]},
    )
    
    company_info = CompanyInfo(strategy="We are an AI company competing with OpenAI, Anthropic, and Google in the LLM space")
    
    print("Running collection with real AI agent...")
    result = await collector.collect(
        team_info_aggregate=team_info,
        company_info=company_info,
    )
    
    print(f"\nCollected {len(result.information)} relevant items:")
    for item in result.information[:5]:
        print(f"  - {item.tagline[:80]}...")
        print(f"    Source: {item.source[:60]}...")
        print(f"    Reason: {item.relevance_logic.reason[:80]}...")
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
            result = await test_fn()
            if result is None:
                print(f"⊘ {name}: SKIPPED")
            elif result:
                print(f"✓ {name}: PASSED")
                results[name] = True
            else:
                print(f"✗ {name}: FAILED")
                results[name] = False
        except Exception as e:
            results[name] = False
            print(f"✗ {name}: ERROR - {e}")
    
    print("\n" + "=" * 50)
    print("Summary:")
    passed = sum(1 for v in results.values() if v)
    print(f"  {passed}/{len(results)} tests passed")


if __name__ == "__main__":
    asyncio.run(main())
