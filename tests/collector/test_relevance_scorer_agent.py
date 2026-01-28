"""
Agent tests for RelevanceScorer that make real LLM calls.

These tests require:
- AZURE_OPENAI_API_KEY environment variable
- AZURE_OPENAI_ENDPOINT environment variable
- AZURE_OPENAI_DEPLOYMENT_NAME environment variable (the deployment name in your Azure resource)

Run with: pytest tests/collector/test_relevance_scorer_agent.py -v -m agent
Skip with: pytest -m "not agent"
"""
import os

import pytest

from ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.relevance_scorer import (
    RelevanceScorer,
)
from ai_market_analyst.domain.data.collected_information import (
    CollectedInformation,
    RelevanceLogic,
    RelevantInfo,
)
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.topic import Topic

# Mark all tests in this module as agent tests
pytestmark = pytest.mark.agent


def has_azure_credentials():
    return (
        bool(os.getenv("AZURE_OPENAI_API_KEY")) and 
        bool(os.getenv("AZURE_OPENAI_ENDPOINT")) and
        bool(os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"))
    )


def get_model_id():
    return os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o-mini")


@pytest.mark.asyncio
@pytest.mark.skipif(not has_azure_credentials(), reason="Azure OpenAI credentials not set")
async def test_real_ai_scores_relevant_results():
    """Test that real AI model can score relevant competitive intelligence results."""
    collected_information = CollectedInformation(information=[
        RelevantInfo(
            tagline="Microsoft announces $10B investment in OpenAI",
            source="https://example.com/microsoft-openai",
            relevance_logic=RelevanceLogic(
                reason="Major competitor making significant AI investment",
                relevant_topics=["AI Strategy", "Cloud Computing"],
            ),
        ),
        RelevantInfo(
            tagline="Google launches new Gemini model with improved reasoning",
            source="https://example.com/google-gemini",
            relevance_logic=RelevanceLogic(
                reason="Competitor product launch in AI space",
                relevant_topics=["AI Strategy"],
            ),
        ),
    ])
    
    team_info = TeamInfoAggregate(
        topics=[Topic(name="AI Strategy"), Topic(name="Cloud Computing")],
        teams_by_topic={"AI Strategy": ["team-1"], "Cloud Computing": ["team-2"]}
    )
    
    scorer = RelevanceScorer(
        azure_openai_model_id=get_model_id(),
        relevance_threshold=50.0,
        days_back=7,
    )
    
    result = await scorer.score_and_filter(collected_information, team_info)
    
    # Verify we got results back
    assert isinstance(result, CollectedInformation)
    
    # Verify scores were assigned
    for info in result.information:
        assert info.relevance_logic.relevance_score is not None
        assert 0 <= info.relevance_logic.relevance_score <= 100


@pytest.mark.asyncio
@pytest.mark.skipif(not has_azure_credentials(), reason="Azure OpenAI credentials not set")
async def test_real_ai_filters_low_relevance_results():
    """Test that real AI filters out low relevance results based on threshold."""
    collected_information = CollectedInformation(information=[
        RelevantInfo(
            tagline="Amazon launches new AWS AI services for enterprise",
            source="https://example.com/aws-ai",
            relevance_logic=RelevanceLogic(
                reason="Direct competitor launching competing AI services",
                relevant_topics=["Cloud Computing", "AI Strategy"],
            ),
        ),
        RelevantInfo(
            tagline="Local bakery wins award for best croissants",
            source="https://example.com/bakery-award",
            relevance_logic=RelevanceLogic(
                reason="Unrelated news about a bakery",
                relevant_topics=["Food Industry"],
            ),
        ),
    ])
    
    team_info = TeamInfoAggregate(
        topics=[Topic(name="Cloud Computing"), Topic(name="AI Strategy")],
        teams_by_topic={"Cloud Computing": ["team-1"], "AI Strategy": ["team-2"]}
    )
    
    scorer = RelevanceScorer(
        azure_openai_model_id=get_model_id(),
        relevance_threshold=70.0,
        days_back=7,
    )
    
    result = await scorer.score_and_filter(collected_information, team_info)
    
    # Verify we got a result
    assert isinstance(result, CollectedInformation)
    
    # The bakery news should likely be filtered out due to low relevance
    # The AWS news should likely pass the threshold
    # Note: Since AI scoring can vary, we just verify the mechanics work
    for info in result.information:
        assert info.relevance_logic.relevance_score is not None
        assert info.relevance_logic.relevance_score >= 70.0


@pytest.mark.asyncio
@pytest.mark.skipif(not has_azure_credentials(), reason="Azure OpenAI credentials not set")
async def test_real_ai_handles_single_result():
    """Test that real AI can score a single result."""
    collected_information = CollectedInformation(information=[
        RelevantInfo(
            tagline="Salesforce acquires Slack competitor for $500M",
            source="https://example.com/salesforce-acquisition",
            relevance_logic=RelevanceLogic(
                reason="Major competitor acquisition in collaboration space",
                relevant_topics=["Enterprise Software"],
            ),
        ),
    ])
    
    team_info = TeamInfoAggregate(
        topics=[Topic(name="Enterprise Software")],
        teams_by_topic={"Enterprise Software": ["team-1"]}
    )
    
    scorer = RelevanceScorer(
        azure_openai_model_id=get_model_id(),
        relevance_threshold=50.0,
        days_back=7,
    )
    
    result = await scorer.score_and_filter(collected_information, team_info)
    
    assert isinstance(result, CollectedInformation)
    assert len(result.information) <= 1
    
    if result.information:
        assert result.information[0].relevance_logic.relevance_score is not None
        assert result.information[0].relevance_logic.relevance_score >= 50.0


@pytest.mark.asyncio
@pytest.mark.skipif(not has_azure_credentials(), reason="Azure OpenAI credentials not set")
async def test_real_ai_handles_empty_results():
    """Test that scorer handles empty input gracefully."""
    collected_information = CollectedInformation(information=[])
    
    team_info = TeamInfoAggregate(
        topics=[Topic(name="AI Strategy")],
        teams_by_topic={"AI Strategy": ["team-1"]}
    )
    
    scorer = RelevanceScorer(
        azure_openai_model_id=get_model_id(),
        relevance_threshold=70.0,
        days_back=7,
    )
    
    result = await scorer.score_and_filter(collected_information, team_info)
    
    assert isinstance(result, CollectedInformation)
    assert len(result.information) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "agent"])
