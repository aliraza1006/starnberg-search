"""
Unit tests for RelevanceEvaluator using mock agent factory.

These tests demonstrate how to inject a mock agent for testing without making real LLM calls.
"""
import pytest
from typing import Optional

from ai_market_analyst.collector.domain.search_client import SearchResult
from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.relevance_evaluator import RelevanceEvaluator
from ai_market_analyst.domain.data.topic import Topic
from ai_market_analyst.domain.data.company_info import CompanyInfo


class MockAgentResponse:
    def __init__(self, content: str):
        self.content = content


class MockAgent:
    def __init__(self, response_content: str):
        self.response_content = response_content
        self.last_input = None
        self.instructions = None
    
    async def arun(self, input: str):
        self.last_input = input
        return MockAgentResponse(self.response_content)


def create_mock_agent_factory(response_content: str):
    """Create a mock agent factory that returns predefined responses."""
    def factory(instructions: Optional[str]):
        agent = MockAgent(response_content)
        agent.instructions = instructions
        return agent
    return factory


@pytest.mark.asyncio
async def test_relevance_evaluator_marks_relevant():
    """Test that evaluator correctly identifies relevant content."""
    mock_response = '''{
        "is_relevant": true,
        "tagline": "Competitor X launches new pricing model",
        "reason": "This represents a competitive threat as they undercut our pricing",
        "relevant_topics": ["Pricing Strategy", "Competitive Moves"]
    }'''
    
    agent_factory = create_mock_agent_factory(mock_response)
    evaluator = RelevanceEvaluator(agent_factory=agent_factory)
    
    result = SearchResult(
        title="Competitor X Announces Price Cut",
        url="https://example.com/news",
        content="Competitor X reduced prices by 30%",
        score=0.9
    )
    
    topic = Topic(name="Pricing Strategy")
    relevant_info = await evaluator.evaluate(result, topic)
    
    assert relevant_info is not None
    assert relevant_info.tagline == "Competitor X launches new pricing model"
    assert relevant_info.source == "https://example.com/news"
    assert "competitive threat" in relevant_info.relevance_logic.reason
    assert len(relevant_info.relevance_logic.relevant_topics) == 2


@pytest.mark.asyncio
async def test_relevance_evaluator_rejects_irrelevant():
    """Test that evaluator correctly rejects irrelevant content."""
    mock_response = '''{
        "is_relevant": false
    }'''
    
    agent_factory = create_mock_agent_factory(mock_response)
    evaluator = RelevanceEvaluator(agent_factory=agent_factory)
    
    result = SearchResult(
        title="General Industry News",
        url="https://example.com/general",
        content="The industry is growing",
        score=0.5
    )
    
    topic = Topic(name="Competitor Activities")
    relevant_info = await evaluator.evaluate(result, topic)
    
    assert relevant_info is None


@pytest.mark.asyncio
async def test_relevance_evaluator_uses_company_context():
    """Test that company info is included in the evaluation."""
    mock_response = '''{
        "is_relevant": true,
        "tagline": "Relevant news",
        "reason": "Impacts our strategy",
        "relevant_topics": ["Strategy"]
    }'''
    
    captured_agent = None
    def capturing_factory(instructions: Optional[str]):
        nonlocal captured_agent
        agent = MockAgent(mock_response)
        agent.instructions = instructions
        captured_agent = agent
        return agent
    
    evaluator = RelevanceEvaluator(agent_factory=capturing_factory)
    
    result = SearchResult(
        title="News Article",
        url="https://example.com/news",
        content="Some content",
        score=0.8
    )
    
    topic = Topic(name="Market Position")
    company_info = CompanyInfo(strategy="We focus on enterprise customers")
    
    await evaluator.evaluate(result, topic, company_info=company_info)
    
    assert captured_agent is not None
    assert "We focus on enterprise customers" in captured_agent.last_input


@pytest.mark.asyncio
async def test_relevance_evaluator_handles_markdown_json():
    """Test that JSON wrapped in markdown code blocks is parsed correctly."""
    mock_response = '''```json
{
    "is_relevant": true,
    "tagline": "Parsed from markdown",
    "reason": "Valid reason",
    "relevant_topics": ["Topic"]
}
```'''
    
    agent_factory = create_mock_agent_factory(mock_response)
    evaluator = RelevanceEvaluator(agent_factory=agent_factory)
    
    result = SearchResult(
        title="Test",
        url="https://example.com/test",
        content="Content",
        score=0.7
    )
    
    topic = Topic(name="Test Topic")
    relevant_info = await evaluator.evaluate(result, topic)
    
    assert relevant_info is not None
    assert relevant_info.tagline == "Parsed from markdown"


@pytest.mark.asyncio
async def test_relevance_evaluator_handles_invalid_json():
    """Test that invalid JSON returns None gracefully."""
    mock_response = 'This is not valid JSON at all'
    
    agent_factory = create_mock_agent_factory(mock_response)
    evaluator = RelevanceEvaluator(agent_factory=agent_factory)
    
    result = SearchResult(
        title="Test",
        url="https://example.com/test",
        content="Content",
        score=0.6
    )
    
    topic = Topic(name="Test Topic")
    relevant_info = await evaluator.evaluate(result, topic)
    
    assert relevant_info is None
