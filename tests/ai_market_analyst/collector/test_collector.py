"""
Agent tests for the Collector module that make real API calls.

These tests require:
- TAVILY_API_KEY environment variable
- AZURE_OPENAI_API_KEY environment variable
- AZURE_OPENAI_ENDPOINT environment variable
- AZURE_OPENAI_DEPLOYMENT_NAME environment variable

Run with: pytest tests/ai_market_analyst/collector/test_collector.py -v -m agent
Skip with: pytest -m "not agent"
"""

import pytest
import os

from ai_market_analyst.domain.data.topic import Topic
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.company_info import CompanyInfo

from ai_market_analyst.collector.domain.search_client import SearchResult
from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.tavily_search_client import TavilySearchClient
from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.source_filter import SourceFilter
from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.query_generator import QueryGenerator
from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.relevance_evaluator import RelevanceEvaluator
from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.collector_impl import CollectorImpl


def has_tavily_credentials():
    return bool(os.getenv("TAVILY_API_KEY"))


def has_azure_credentials():
    return (
        bool(os.getenv("AZURE_OPENAI_API_KEY")) and
        bool(os.getenv("AZURE_OPENAI_ENDPOINT")) and
        bool(os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"))
    )


def get_model_id():
    return os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o-mini")


@pytest.mark.asyncio
@pytest.mark.tavily
@pytest.mark.skipif(not has_tavily_credentials(), reason="TAVILY_API_KEY not set")
async def test_search_client():
    """Test TavilySearchClient with real Tavily API."""
    client = TavilySearchClient()
    results = await client.search("AI market trends 2024", max_results=3)
    
    assert len(results) > 0, "Should find at least one result"
    assert all(isinstance(r, SearchResult) for r in results)


def test_source_filter():
    """Test SourceFilter logic (no API calls needed)."""
    filter = SourceFilter()
    
    test_results = [
        SearchResult(title="Good News", url="https://techcrunch.com/article", content="content", score=0.9),
        SearchResult(title="Social Media", url="https://twitter.com/post", content="content", score=0.8),
        SearchResult(title="Another Good", url="https://reuters.com/news", content="content", score=0.7),
    ]
    
    filtered = filter.filter(test_results)
    
    assert len(filtered) == 2, "Should filter out twitter.com"
    assert all("twitter.com" not in r.url for r in filtered)


@pytest.mark.asyncio
@pytest.mark.tavily
@pytest.mark.agent
@pytest.mark.skipif(
    not has_tavily_credentials() or not has_azure_credentials(),
    reason="TAVILY_API_KEY and Azure OpenAI credentials required"
)
async def test_full_collector():
    """Test the full Collector pipeline with real AI agent and search."""
    search_client = TavilySearchClient()
    source_filter = SourceFilter()
    query_generator = QueryGenerator(
        queries_per_topic=2,
        azure_openai_model_id=get_model_id()
    )
    relevance_evaluator = RelevanceEvaluator(
        azure_openai_model_id=get_model_id()
    )
    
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
    
    result = await collector.collect(
        team_info_aggregate=team_info,
        company_info=company_info,
    )
    
    # Verify we got results
    assert isinstance(result.information, list)
    # Note: May not always find results depending on search quality
    # so we just verify the structure is correct


