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
    RelevantResultTracker,
)
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.topic import Topic
from ai_market_analyst.domain.data.expert_input import ExpertInput
from ai_market_analyst.domain.data.company_info import CompanyInfo


class TestTavilySearchTool:
    """Tests for the TavilySearchTool with built-in filtering."""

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

    def test_is_blocked_domain(self):
        """Test blocked domain detection."""
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            tool = TavilySearchTool()
            
            assert tool._is_blocked_domain("https://twitter.com/post") is True
            assert tool._is_blocked_domain("https://facebook.com/page") is True
            assert tool._is_blocked_domain("https://linkedin.com/article") is True
            assert tool._is_blocked_domain("https://techcrunch.com/article") is False
            assert tool._is_blocked_domain("https://reuters.com/news") is False

    def test_is_blocked_domain_with_subdomain(self):
        """Test blocked domain detection with subdomains."""
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            tool = TavilySearchTool()
            
            assert tool._is_blocked_domain("https://mobile.twitter.com/post") is True
            assert tool._is_blocked_domain("https://www.facebook.com/page") is True

    def test_custom_blocked_domains(self):
        """Test with custom blocked domains."""
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            tool = TavilySearchTool(blocked_domains=["example.com", "test.com"])
            
            assert tool._is_blocked_domain("https://example.com/article") is True
            assert tool._is_blocked_domain("https://test.com/page") is True
            assert tool._is_blocked_domain("https://other.com/article") is False

    def test_is_duplicate(self):
        """Test duplicate URL detection."""
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            tool = TavilySearchTool()
            
            tool._seen_urls.add("https://example.com/1")
            
            assert tool._is_duplicate("https://example.com/1") is True
            assert tool._is_duplicate("https://example.com/2") is False

    def test_clear_seen_urls(self):
        """Test clearing seen URLs."""
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            tool = TavilySearchTool()
            
            tool._seen_urls.add("https://example.com/1")
            tool._seen_urls.add("https://example.com/2")
            assert len(tool._seen_urls) == 2
            
            tool.clear_seen_urls()
            assert len(tool._seen_urls) == 0

    def test_extract_domain(self):
        """Test domain extraction from URLs."""
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            tool = TavilySearchTool()
            
            assert tool._extract_domain("https://www.example.com/path") == "example.com"
            assert tool._extract_domain("https://example.com/path") == "example.com"
            assert tool._extract_domain("https://blog.example.com/path") == "blog.example.com"

    @pytest.mark.asyncio
    async def test_search_filters_blocked_domains(self):
        """Test that search filters out blocked domains."""
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            tool = TavilySearchTool()
            
            mock_response = {
                "results": [
                    {"title": "Good", "url": "https://techcrunch.com/article", "content": "Content", "score": 0.9},
                    {"title": "Blocked", "url": "https://twitter.com/post", "content": "Content", "score": 0.8},
                    {"title": "Also Good", "url": "https://reuters.com/news", "content": "Content", "score": 0.7},
                ]
            }
            
            tool._client.search = AsyncMock(return_value=mock_response)
            
            output = await tool.search("test query", max_results=10)
            
            assert len(output.results) == 2
            assert output.filtered_count == 1
            assert all("twitter.com" not in r.url for r in output.results)

    @pytest.mark.asyncio
    async def test_search_deduplicates_urls(self):
        """Test that search deduplicates URLs across calls."""
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            tool = TavilySearchTool()
            
            mock_response = {
                "results": [
                    {"title": "First", "url": "https://example.com/1", "content": "Content", "score": 0.9},
                    {"title": "Second", "url": "https://example.com/2", "content": "Content", "score": 0.8},
                ]
            }
            
            tool._client.search = AsyncMock(return_value=mock_response)
            
            # First search
            output1 = await tool.search("test query", max_results=10)
            assert len(output1.results) == 2
            assert output1.duplicate_count == 0
            
            # Second search with same URLs
            output2 = await tool.search("test query 2", max_results=10)
            assert len(output2.results) == 0
            assert output2.duplicate_count == 2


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
            assert "mark_as_relevant" in prompt
            assert "5" in prompt  # max_results_per_query
            # Verify filtering is mentioned as built-in
            assert "automatically filtered" in prompt or "filtered" in prompt.lower()


class TestRelevantResultTracker:
    """Tests for the RelevantResultTracker."""

    def test_mark_as_relevant(self):
        """Test marking a result as relevant."""
        tracker = RelevantResultTracker()
        
        result = tracker.mark_as_relevant(
            title="Test Article",
            url="https://example.com/article",
            content="Test content",
            tagline="Competitor launches new product",
            reason="Direct competition in our market",
            relevant_topics=["AI Strategy", "Product Launches"],
        )
        
        assert "Marked as relevant" in result
        assert tracker.get_marked_count() == 1
        
        results = tracker.get_relevant_results()
        assert len(results) == 1
        assert results[0].tagline == "Competitor launches new product"
        assert results[0].source == "https://example.com/article"
        assert results[0].relevance_logic.reason == "Direct competition in our market"
        assert "AI Strategy" in results[0].relevance_logic.relevent_topics

    def test_mark_duplicate_url(self):
        """Test that duplicate URLs are not marked twice."""
        tracker = RelevantResultTracker()
        
        tracker.mark_as_relevant(
            title="First Article",
            url="https://example.com/article",
            content="Content 1",
            tagline="Tagline 1",
            reason="Reason 1",
            relevant_topics=["Topic 1"],
        )
        
        result = tracker.mark_as_relevant(
            title="Same Article",
            url="https://example.com/article",
            content="Content 2",
            tagline="Tagline 2",
            reason="Reason 2",
            relevant_topics=["Topic 2"],
        )
        
        assert "already marked" in result
        assert tracker.get_marked_count() == 1

    def test_mark_multiple_results(self):
        """Test marking multiple different results."""
        tracker = RelevantResultTracker()
        
        tracker.mark_as_relevant(
            title="Article 1",
            url="https://example.com/1",
            content="Content 1",
            tagline="Tagline 1",
            reason="Reason 1",
            relevant_topics=["Topic A"],
        )
        
        tracker.mark_as_relevant(
            title="Article 2",
            url="https://example.com/2",
            content="Content 2",
            tagline="Tagline 2",
            reason="Reason 2",
            relevant_topics=["Topic B"],
        )
        
        assert tracker.get_marked_count() == 2
        results = tracker.get_relevant_results()
        assert len(results) == 2

    def test_clear(self):
        """Test clearing the tracker."""
        tracker = RelevantResultTracker()
        
        tracker.mark_as_relevant(
            title="Article",
            url="https://example.com/article",
            content="Content",
            tagline="Tagline",
            reason="Reason",
            relevant_topics=["Topic"],
        )
        
        assert tracker.get_marked_count() == 1
        
        tracker.clear()
        
        assert tracker.get_marked_count() == 0
        assert len(tracker.get_relevant_results()) == 0

    def test_get_relevant_results_returns_copy(self):
        """Test that get_relevant_results returns a copy."""
        tracker = RelevantResultTracker()
        
        tracker.mark_as_relevant(
            title="Article",
            url="https://example.com/article",
            content="Content",
            tagline="Tagline",
            reason="Reason",
            relevant_topics=["Topic"],
        )
        
        results1 = tracker.get_relevant_results()
        results2 = tracker.get_relevant_results()
        
        # Should be equal but not the same object
        assert results1 == results2
        assert results1 is not results2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
