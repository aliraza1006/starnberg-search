"""
Unit tests for QueryGenerator using mock agent factory.

These tests demonstrate how to inject a mock agent for testing without making real LLM calls.
"""
from typing import Optional

from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.query_generator import QueryGenerator
from ai_market_analyst.domain.data.topic import Topic
import pytest

from ai_market_analyst.collector import QueryGenerator
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.domain.data.topic import Topic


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
async def test_query_generator_generates_queries():
    """Test that QueryGenerator can generate queries using mock agent."""
    mock_response = '["Query 1 about competitors", "Query 2 about market", "Query 3 about pricing"]'
    agent_factory = create_mock_agent_factory(mock_response)
    
    generator = QueryGenerator(
        queries_per_topic=3,
        agent_factory=agent_factory
    )
    
    topic = Topic(name="Cloud Infrastructure")
    queries = await generator.generate_queries(topic)
    
    assert len(queries) == 3
    assert "Query 1 about competitors" in queries
    assert "Query 2 about market" in queries
    assert "Query 3 about pricing" in queries


@pytest.mark.asyncio
async def test_query_generator_uses_company_context():
    """Test that company info is included in the prompt."""
    mock_response = '["Query with context"]'
    
    # Create a factory that captures the agent for inspection
    captured_agent = None
    def capturing_factory(instructions: Optional[str]):
        nonlocal captured_agent
        agent = MockAgent(mock_response)
        agent.instructions = instructions
        captured_agent = agent
        return agent
    
    generator = QueryGenerator(
        queries_per_topic=1,
        agent_factory=capturing_factory
    )
    
    topic = Topic(name="AI Models")
    company_info = CompanyInfo(strategy="We compete with OpenAI and Anthropic")
    
    queries = await generator.generate_queries(topic, company_info=company_info)
    
    assert captured_agent is not None
    assert "We compete with OpenAI and Anthropic" in captured_agent.last_input


@pytest.mark.asyncio
async def test_query_generator_handles_json_parsing():
    """Test that JSON responses are correctly parsed."""
    mock_response = '''```json
["Parsed query 1", "Parsed query 2"]
```'''
    
    agent_factory = create_mock_agent_factory(mock_response)
    generator = QueryGenerator(queries_per_topic=2, agent_factory=agent_factory)
    
    topic = Topic(name="DevOps")
    queries = await generator.generate_queries(topic)
    
    assert len(queries) == 2
    assert "Parsed query 1" in queries


@pytest.mark.asyncio
async def test_query_generator_handles_invalid_json():
    """Test that invalid JSON falls back gracefully."""
    mock_response = 'This is not valid JSON'
    
    agent_factory = create_mock_agent_factory(mock_response)
    generator = QueryGenerator(queries_per_topic=3, agent_factory=agent_factory)
    
    topic = Topic(name="Machine Learning")
    queries = await generator.generate_queries(topic)
    
    # Should return the raw response as a single query
    assert len(queries) == 1
    assert queries[0] == 'This is not valid JSON'
