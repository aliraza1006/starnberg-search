"""
Test script for the AgenticCollector implementation.
"""
import asyncio
import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from ai_market_analyst.collector.implementation.agentic_tavily_implementation import AgenticCollector
from ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.tavily_search_tool import (
    TavilySearchTool,
    TavilySearchResult,
    TavilySearchOutput,
)
from ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.relevance_filter_tool import (
    RelevanceFilterTool,
)
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.topic import Topic
from ai_market_analyst.domain.data.expert_input import ExpertInput
from ai_market_analyst.domain.data.company_info import CompanyInfo


class TestTavilySearchTool:
    """Tests for the TavilySearchTool."""

    def test_init_with_api_key(self):
        """Test initialization with explicit API key."""
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            tool = TavilySearchTool(api_key="explicit-key")
            assert tool._api_key == "explicit-key"

    def test_init_from_env(self):
        """Test initialization from environment variable."""
        with patch.dict(os.environ, {"TAVILY_API_KEY": "env-key"}):
            tool = TavilySearchTool()
            assert tool._api_key == "env-key"

    def test_init_missing_api_key(self):
        """Test initialization fails without API key."""
        with patch.dict(os.environ, {}, clear=True):
            if "TAVILY_API_KEY" in os.environ:
                del os.environ["TAVILY_API_KEY"]
            with pytest.raises(ValueError, match="TAVILY_API_KEY is required"):
                TavilySearchTool()


class TestRelevanceFilterTool:
    """Tests for the RelevanceFilterTool."""

    def test_filter_blocked_domains(self):
        """Test filtering of blocked domains."""
        tool = RelevanceFilterTool()
        
        results = [
            TavilySearchResult(title="Good", url="https://techcrunch.com/article", content="Content", score=0.9),
            TavilySearchResult(title="Blocked", url="https://twitter.com/post", content="Content", score=0.8),
            TavilySearchResult(title="Also Good", url="https://reuters.com/news", content="Content", score=0.7),
            TavilySearchResult(title="Blocked Too", url="https://www.facebook.com/page", content="Content", score=0.6),
        ]
        
        filtered = tool.filter_blocked_domains(results)
        
        assert len(filtered) == 2
        assert all("twitter.com" not in r.url and "facebook.com" not in r.url for r in filtered)

    def test_deduplicate_by_url(self):
        """Test deduplication by URL."""
        tool = RelevanceFilterTool()
        seen_urls = set()
        
        results = [
            TavilySearchResult(title="First", url="https://example.com/1", content="Content", score=0.9),
            TavilySearchResult(title="Duplicate", url="https://example.com/1", content="Content", score=0.8),
            TavilySearchResult(title="Second", url="https://example.com/2", content="Content", score=0.7),
        ]
        
        unique = tool.deduplicate_by_url(results, seen_urls)
        
        assert len(unique) == 2
        assert "https://example.com/1" in seen_urls
        assert "https://example.com/2" in seen_urls

    def test_custom_blocked_domains(self):
        """Test with custom blocked domains."""
        tool = RelevanceFilterTool(blocked_domains=["example.com"])
        
        results = [
            TavilySearchResult(title="Blocked", url="https://example.com/article", content="Content", score=0.9),
            TavilySearchResult(title="Allowed", url="https://other.com/article", content="Content", score=0.8),
        ]
        
        filtered = tool.filter_blocked_domains(results)
        
        assert len(filtered) == 1
        assert filtered[0].title == "Allowed"


class TestAgenticCollector:
    """Tests for the AgenticCollector."""

    def test_init(self):
        """Test initialization."""
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            collector = AgenticCollector(
                azure_openai_model_id="gpt-4o-mini",
                max_results_per_query=5,
            )
            assert collector._azure_openai_model_id == "gpt-4o-mini"
            assert collector._max_results_per_query == 5

    def test_build_user_prompt(self):
        """Test user prompt building."""
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            collector = AgenticCollector()
            
            team_info_aggregate = TeamInfoAggregate(
                topics=[
                    Topic(name="AI Competitors"),
                    Topic(name="Cloud Pricing"),
                ],
                teams_by_topic={
                    "AI Competitors": ["team-1"],
                    "Cloud Pricing": ["team-2"],
                }
            )
            expert_input = ExpertInput(guidelines="Focus on enterprise solutions")
            company_info = CompanyInfo(strategy="Expand into enterprise market")
            
            prompt = collector._build_user_prompt(team_info_aggregate, expert_input, company_info)
            
            assert "AI Competitors" in prompt
            assert "Cloud Pricing" in prompt
            assert "Focus on enterprise solutions" in prompt
            assert "Expand into enterprise market" in prompt
            assert "1 teams subscribed" in prompt  # Each topic has 1 team
            assert "team-1" not in prompt  # Team IDs should NOT be exposed
            assert "team-2" not in prompt  # Team IDs should NOT be exposed

    def test_build_system_prompt(self):
        """Test system prompt building."""
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            collector = AgenticCollector(max_results_per_query=5)
            
            prompt = collector._build_system_prompt()
            
            assert "tavily_search" in prompt
            assert "filter_blocked_domains" in prompt
            assert "deduplicate_results" in prompt
            assert "mark_as_relevant" in prompt
            assert "5" in prompt  # max_results_per_query


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
