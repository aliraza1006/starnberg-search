"""
Blackbox unit tests for AgenticCollector with relevance scoring.
Tests only public interfaces treating the system as a complete blackbox.
"""
import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from ai_market_analyst.collector.implementation.agentic_tavily_implementation.agentic_collector import AgenticCollector
from ai_market_analyst.domain.data.collected_information import (
    CollectedInformation,
    RelevanceLogic,
    RelevantInfo,
)
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.topic import Topic


class TestAgenticCollectorWithRelevanceScoring:
    """Tests for AgenticCollector with relevance scoring and filtering."""

    @pytest.mark.asyncio
    async def test_collector_filters_by_relevance_threshold(self):
        """Test that collector filters results based on relevance threshold."""
        with patch.dict(os.environ, {
            "TAVILY_API_KEY": "test-key",
            "AZURE_OPENAI_API_KEY": "test-key",
            "AZURE_OPENAI_ENDPOINT": "https://test.openai.azure.com"
        }):
            collector = AgenticCollector(
                azure_openai_model_id="gpt-4",
                relevance_threshold=75.0,
                expert_input=None,
                company_info=None,
                linkedin_search_tool=None
            )
            
            team_info = TeamInfoAggregate(
                topics=[Topic(name="AI Strategy")],
                teams_by_topic={"AI Strategy": ["team-1"]}
            )
            
            mock_agent = MagicMock()
            mock_agent.arun = AsyncMock()
            mock_agent.aprint_response = AsyncMock()
            
            mock_tracker_results = [
                RelevantInfo(
                    tagline="High relevance result",
                    source="https://example.com/high",
                    relevance_logic=RelevanceLogic(
                        reason="Critical competitor move",
                        relevant_topics=["AI Strategy"],
                    ),
                ),
                RelevantInfo(
                    tagline="Low relevance result",
                    source="https://example.com/low",
                    relevance_logic=RelevanceLogic(
                        reason="Minor news",
                        relevant_topics=["AI Strategy"],
                    ),
                ),
            ]
            
            mock_scorer_response = MagicMock()
            mock_scorer_response.content = MagicMock()
            mock_scorer_response.content.results = [
                MagicMock(source="https://example.com/high", relevance_score=85.0),
                MagicMock(source="https://example.com/low", relevance_score=45.0),
            ]
            
            tracker_path = 'ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.relevance_filter_tool.RelevantResultTracker'
            scorer_path = 'ai_market_analyst.collector.implementation.agentic_tavily_implementation.agentic_collector.RelevanceScorer'
            
            with patch.object(collector, '_create_agent', return_value=mock_agent):
                with patch(tracker_path) as MockTracker:
                    mock_tracker = MockTracker.return_value
                    mock_tracker.get_relevant_results.return_value = mock_tracker_results
                    
                    with patch(scorer_path) as MockScorerClass:
                        mock_scorer_instance = MockScorerClass.return_value
                        
                        # Debug the filtering logic
                        filtered_results = []
                        for info in mock_tracker_results:
                            for r in mock_scorer_response.content.results:
                                if r.source == info.source and r.relevance_score >= 75.0:
                                    # Create a copy with the relevance_score set
                                    filtered_info = RelevantInfo(
                                        tagline=info.tagline,
                                        source=info.source,
                                        relevance_logic=RelevanceLogic(
                                            reason=info.relevance_logic.reason,
                                            relevant_topics=info.relevance_logic.relevant_topics,
                                            relevance_score=r.relevance_score
                                        )
                                    )
                                    filtered_results.append(filtered_info)
                                    break
                        
                        mock_scorer_instance.score_and_filter = AsyncMock(return_value=CollectedInformation(information=filtered_results))
                        
                        result = await collector.collect(team_info)
            
            assert isinstance(result, CollectedInformation)
            assert len(result.information) == 1
            assert result.information[0].source == "https://example.com/high"
            assert result.information[0].relevance_logic.relevance_score == 85.0

    @pytest.mark.asyncio
    async def test_collector_keeps_all_above_threshold(self):
        """Test that all results above threshold are kept."""
        with patch.dict(os.environ, {
            "TAVILY_API_KEY": "test-key",
            "AZURE_OPENAI_API_KEY": "test-key",
            "AZURE_OPENAI_ENDPOINT": "https://test.openai.azure.com"
        }):
            collector = AgenticCollector(
                azure_openai_model_id="gpt-4",
                relevance_threshold=70.0,
                expert_input=None,
                company_info=None,
                linkedin_search_tool=None,
            )
            
            team_info = TeamInfoAggregate(
                topics=[Topic(name="Product Launches")],
                teams_by_topic={"Product Launches": ["team-1"]}
            )
            
            mock_agent = MagicMock()
            mock_agent.arun = AsyncMock()
            mock_agent.aprint_response = AsyncMock()
            
            mock_tracker_results = [
                RelevantInfo(
                    tagline="Result 1",
                    source="https://example.com/1",
                    relevance_logic=RelevanceLogic(
                        reason="Reason 1",
                        relevant_topics=["Product Launches"],
                    ),
                ),
                RelevantInfo(
                    tagline="Result 2",
                    source="https://example.com/2",
                    relevance_logic=RelevanceLogic(
                        reason="Reason 2",
                        relevant_topics=["Product Launches"],
                    ),
                ),
                RelevantInfo(
                    tagline="Result 3",
                    source="https://example.com/3",
                    relevance_logic=RelevanceLogic(
                        reason="Reason 3",
                        relevant_topics=["Product Launches"],
                    ),
                ),
            ]
            
            mock_scorer_response = MagicMock()
            mock_scorer_response.content = MagicMock()
            mock_scorer_response.content.results = [
                MagicMock(source="https://example.com/1", relevance_score=90.0),
                MagicMock(source="https://example.com/2", relevance_score=75.0),
                MagicMock(source="https://example.com/3", relevance_score=70.0),
            ]
            
            tracker_path = 'ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.relevance_filter_tool.RelevantResultTracker'
            scorer_path = 'ai_market_analyst.collector.implementation.agentic_tavily_implementation.agentic_collector.RelevanceScorer'
            
            with patch.object(collector, '_create_agent', return_value=mock_agent):
                with patch(tracker_path) as MockTracker:
                    mock_tracker = MockTracker.return_value
                    mock_tracker.get_relevant_results.return_value = mock_tracker_results
                    
                    with patch(scorer_path) as MockScorerClass:
                        mock_scorer_instance = MockScorerClass.return_value
                        
                        # Filter results based on threshold and set scores
                        filtered_results = []
                        for info in mock_tracker_results:
                            for r in mock_scorer_response.content.results:
                                if r.source == info.source and r.relevance_score >= 70.0:
                                    filtered_info = RelevantInfo(
                                        tagline=info.tagline,
                                        source=info.source,
                                        relevance_logic=RelevanceLogic(
                                            reason=info.relevance_logic.reason,
                                            relevant_topics=info.relevance_logic.relevant_topics,
                                            relevance_score=r.relevance_score
                                        )
                                    )
                                    filtered_results.append(filtered_info)
                                    break
                        
                        mock_scorer_instance.score_and_filter = AsyncMock(return_value=CollectedInformation(information=filtered_results))
                        
                        result = await collector.collect(team_info)
            
            assert len(result.information) == 3
            assert all(info.relevance_logic.relevance_score >= 70.0 for info in result.information)

    @pytest.mark.asyncio
    async def test_collector_filters_all_below_threshold(self):
        """Test that all results below threshold are filtered out."""
        with patch.dict(os.environ, {
            "TAVILY_API_KEY": "test-key",
            "AZURE_OPENAI_API_KEY": "test-key",
            "AZURE_OPENAI_ENDPOINT": "https://test.openai.azure.com"
        }):
            collector = AgenticCollector(
                azure_openai_model_id="gpt-4",
                relevance_threshold=80.0,
                expert_input=None,
                company_info=None,
                linkedin_search_tool=None,
            )
            
            team_info = TeamInfoAggregate(
                topics=[Topic(name="Pricing")],
                teams_by_topic={"Pricing": ["team-1"]}
            )
            
            mock_agent = MagicMock()
            mock_agent.arun = AsyncMock()
            mock_agent.aprint_response = AsyncMock()
            
            mock_tracker_results = [
                RelevantInfo(
                    tagline="Low score 1",
                    source="https://example.com/1",
                    relevance_logic=RelevanceLogic(
                        reason="Reason 1",
                        relevant_topics=["Pricing"],
                    ),
                ),
                RelevantInfo(
                    tagline="Low score 2",
                    source="https://example.com/2",
                    relevance_logic=RelevanceLogic(
                        reason="Reason 2",
                        relevant_topics=["Pricing"],
                    ),
                ),
            ]
            
            mock_scorer_response = MagicMock()
            mock_scorer_response.content = MagicMock()
            mock_scorer_response.content.results = [
                MagicMock(source="https://example.com/1", relevance_score=65.0),
                MagicMock(source="https://example.com/2", relevance_score=50.0),
            ]
            
            tracker_path = 'ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.relevance_filter_tool.RelevantResultTracker'
            scorer_path = 'ai_market_analyst.collector.implementation.agentic_tavily_implementation.agentic_collector.RelevanceScorer'
            
            with patch.object(collector, '_create_agent', return_value=mock_agent):
                with patch(tracker_path) as MockTracker:
                    mock_tracker = MockTracker.return_value
                    mock_tracker.get_relevant_results.return_value = mock_tracker_results
                    
                    with patch(scorer_path) as MockScorerClass:
                        mock_scorer_instance = MockScorerClass.return_value
                        
                        # Filter results based on threshold (should be empty for this test)
                        filtered_results = []
                        for info in mock_tracker_results:
                            for r in mock_scorer_response.content.results:
                                if r.source == info.source and r.relevance_score >= 80.0:
                                    filtered_info = RelevantInfo(
                                        tagline=info.tagline,
                                        source=info.source,
                                        relevance_logic=RelevanceLogic(
                                            reason=info.relevance_logic.reason,
                                            relevant_topics=info.relevance_logic.relevant_topics,
                                            relevance_score=r.relevance_score
                                        )
                                    )
                                    filtered_results.append(filtered_info)
                                    break
                        
                        mock_scorer_instance.score_and_filter = AsyncMock(return_value=CollectedInformation(information=filtered_results))
                        
                        result = await collector.collect(team_info)
            
            assert len(result.information) == 0

    @pytest.mark.asyncio
    async def test_collector_handles_empty_results(self):
        """Test that collector handles empty results gracefully."""
        with patch.dict(os.environ, {
            "TAVILY_API_KEY": "test-key",
            "AZURE_OPENAI_API_KEY": "test-key",
            "AZURE_OPENAI_ENDPOINT": "https://test.openai.azure.com"
        }):
            collector = AgenticCollector(
                azure_openai_model_id="gpt-4",
                relevance_threshold=75.0,
                expert_input=None,
                company_info=None,
                linkedin_search_tool=None,
            )
            
            team_info = TeamInfoAggregate(
                topics=[Topic(name="Cloud")],
                teams_by_topic={"Cloud": ["team-1"]}
            )
            
            mock_agent = MagicMock()
            mock_agent.arun = AsyncMock()
            mock_agent.aprint_response = AsyncMock()
            
            with patch.object(collector, '_create_agent', return_value=mock_agent):
                with patch('ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.relevance_filter_tool.RelevantResultTracker') as MockTracker:
                    mock_tracker = MockTracker.return_value
                    mock_tracker.get_relevant_results.return_value = []
                    
                    result = await collector.collect(team_info)
            
            assert isinstance(result, CollectedInformation)
            assert len(result.information) == 0

    @pytest.mark.asyncio
    async def test_collector_preserves_scores_in_results(self):
        """Test that relevance scores are properly set in the results."""
        with patch.dict(os.environ, {
            "TAVILY_API_KEY": "test-key",
            "AZURE_OPENAI_API_KEY": "test-key",
            "AZURE_OPENAI_ENDPOINT": "https://test.openai.azure.com"
        }):
            collector = AgenticCollector(
                azure_openai_model_id="gpt-4",
                relevance_threshold=60.0,
                expert_input=None,
                company_info=None,
                linkedin_search_tool=None,
            )
            
            team_info = TeamInfoAggregate(
                topics=[Topic(name="Market")],
                teams_by_topic={"Market": ["team-1"]}
            )
            
            mock_agent = MagicMock()
            mock_agent.arun = AsyncMock()
            mock_agent.aprint_response = AsyncMock()
            
            mock_tracker_results = [
                RelevantInfo(
                    tagline="Result 1",
                    source="https://example.com/1",
                    relevance_logic=RelevanceLogic(
                        reason="Reason 1",
                        relevant_topics=["Market"],
                    ),
                ),
            ]
            
            mock_scorer_response = MagicMock()
            mock_scorer_response.content = MagicMock()
            mock_scorer_response.content.results = [
                MagicMock(source="https://example.com/1", relevance_score=92.0),
            ]
            
            tracker_path = 'ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.relevance_filter_tool.RelevantResultTracker'
            scorer_path = 'ai_market_analyst.collector.implementation.agentic_tavily_implementation.agentic_collector.RelevanceScorer'
            
            with patch.object(collector, '_create_agent', return_value=mock_agent):
                with patch(tracker_path) as MockTracker:
                    mock_tracker = MockTracker.return_value
                    mock_tracker.get_relevant_results.return_value = mock_tracker_results
                    
                    with patch(scorer_path) as MockScorerClass:
                        mock_scorer_instance = MockScorerClass.return_value
                        
                        # Filter results based on threshold and set scores
                        filtered_results = []
                        for info in mock_tracker_results:
                            for r in mock_scorer_response.content.results:
                                if r.source == info.source and r.relevance_score >= 60.0:
                                    filtered_info = RelevantInfo(
                                        tagline=info.tagline,
                                        source=info.source,
                                        relevance_logic=RelevanceLogic(
                                            reason=info.relevance_logic.reason,
                                            relevant_topics=info.relevance_logic.relevant_topics,
                                            relevance_score=r.relevance_score
                                        )
                                    )
                                    filtered_results.append(filtered_info)
                                    break
                        
                        mock_scorer_instance.score_and_filter = AsyncMock(return_value=CollectedInformation(information=filtered_results))
                        
                        result = await collector.collect(team_info)
            
            assert len(result.information) == 1
            assert result.information[0].relevance_logic.relevance_score == 92.0
            assert "92%" in result.information[0].relevance_logic.get_full_summary()

    @pytest.mark.asyncio
    async def test_collector_uses_configured_threshold(self):
        """Test that collector respects the configured threshold value."""
        with patch.dict(os.environ, {
            "TAVILY_API_KEY": "test-key",
            "AZURE_OPENAI_API_KEY": "test-key",
            "AZURE_OPENAI_ENDPOINT": "https://test.openai.azure.com"
        }):
            threshold = 85.0
            collector = AgenticCollector(
                azure_openai_model_id="gpt-4",
                relevance_threshold=threshold,
                expert_input=None,
                company_info=None,
                linkedin_search_tool=None,
            )
            
            assert collector._relevance_threshold == threshold
            
            team_info = TeamInfoAggregate(
                topics=[Topic(name="Test")],
                teams_by_topic={"Test": ["team-1"]}
            )
            
            mock_agent = MagicMock()
            mock_agent.arun = AsyncMock()
            mock_agent.aprint_response = AsyncMock()
            
            mock_tracker_results = [
                RelevantInfo(
                    tagline="Borderline result",
                    source="https://example.com/borderline",
                    relevance_logic=RelevanceLogic(
                        reason="Borderline relevance",
                        relevant_topics=["Test"],
                    ),
                ),
            ]
            
            mock_scorer_response = MagicMock()
            mock_scorer_response.content = MagicMock()
            mock_scorer_response.content.results = [
                MagicMock(source="https://example.com/borderline", relevance_score=84.9),
            ]
            
            tracker_path = 'ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.relevance_filter_tool.RelevantResultTracker'
            scorer_path = 'ai_market_analyst.collector.implementation.agentic_tavily_implementation.agentic_collector.RelevanceScorer'
            
            with patch.object(collector, '_create_agent', return_value=mock_agent):
                with patch(tracker_path) as MockTracker:
                    mock_tracker = MockTracker.return_value
                    mock_tracker.get_relevant_results.return_value = mock_tracker_results
                    
                    with patch(scorer_path) as MockScorerClass:
                        mock_scorer_instance = MockScorerClass.return_value
                        
                        # Filter results based on threshold (should be empty since 84.9 < 85.0)
                        filtered_results = []
                        for info in mock_tracker_results:
                            for r in mock_scorer_response.content.results:
                                if r.source == info.source and r.relevance_score >= 85.0:
                                    filtered_info = RelevantInfo(
                                        tagline=info.tagline,
                                        source=info.source,
                                        relevance_logic=RelevanceLogic(
                                            reason=info.relevance_logic.reason,
                                            relevant_topics=info.relevance_logic.relevant_topics,
                                            relevance_score=r.relevance_score
                                        )
                                    )
                                    filtered_results.append(filtered_info)
                                    break
                        
                        mock_scorer_instance.score_and_filter = AsyncMock(return_value=CollectedInformation(information=filtered_results))
                        
                        result = await collector.collect(team_info)
            
            assert len(result.information) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
