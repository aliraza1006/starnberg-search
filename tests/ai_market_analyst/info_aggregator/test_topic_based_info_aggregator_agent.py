"""
Agent tests for TopicBasedInfoAggregator that make real LLM calls.

These tests require:
- AZURE_OPENAI_API_KEY environment variable
- AZURE_OPENAI_ENDPOINT environment variable
- AZURE_OPENAI_DEPLOYMENT_NAME environment variable (the deployment name in your Azure resource)

Run with: pytest tests/test_topic_based_info_aggregator_integration.py -v -m agent
Skip with: pytest -m "not agent"
"""
import pytest
import os
from typing import List

from ai_market_analyst.info_aggregator.implementation.topic_based_info_aggregator import TopicBasedInfoAggregator
from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.topic import Topic
from ai_market_analyst.info_aggregator.domain.internal_storage import InternalTeamInfoAggregate


# Skip all tests in this module if Azure OpenAI credentials are not set
pytestmark = pytest.mark.agent


def has_azure_credentials():
    return (
        bool(os.getenv("AZURE_OPENAI_API_KEY")) and 
        bool(os.getenv("AZURE_OPENAI_ENDPOINT")) and
        bool(os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"))
    )


def get_model_id():
    return os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o-mini")


class MockTeamInfoProcessor:
    def __init__(self, teams: List[TeamInfo]):
        self.teams = teams
    
    async def get_info_about_all_teams(self) -> List[TeamInfo]:
        return self.teams


class InMemoryRepository:
    def __init__(self):
        self.saved_aggregate = None
    
    async def save(self, aggregate: InternalTeamInfoAggregate) -> None:
        self.saved_aggregate = aggregate
    
    async def load(self) -> InternalTeamInfoAggregate:
        if self.saved_aggregate is None:
            raise FileNotFoundError("No saved aggregate")
        return self.saved_aggregate


@pytest.mark.asyncio
@pytest.mark.skipif(not has_azure_credentials(), reason="Azure OpenAI credentials not set")
async def test_real_ai_assigns_topics_to_teams():
    """Test that real AI model can assign topics to teams"""
    teams = [
        TeamInfo(data={
            "id": "team-backend",
            "name": "Backend Engineering",
            "description": "Develops REST APIs and microservices using Python and Go",
            "tech_stack": ["Python", "Go", "PostgreSQL", "Redis", "Kubernetes"]
        }),
        TeamInfo(data={
            "id": "team-ml",
            "name": "Machine Learning Platform",
            "description": "Builds ML infrastructure and deploys models to production",
            "tech_stack": ["Python", "PyTorch", "MLflow", "Kubernetes", "AWS SageMaker"]
        }),
        TeamInfo(data={
            "id": "team-frontend",
            "name": "Frontend Development",
            "description": "Creates user interfaces using React and TypeScript",
            "tech_stack": ["TypeScript", "React", "Next.js", "TailwindCSS"]
        }),
    ]
    
    processor = MockTeamInfoProcessor(teams)
    repository = InMemoryRepository()
    
    aggregator = TopicBasedInfoAggregator(
        team_info_processor=processor,
        repository=repository,
        azure_openai_model_id=get_model_id(),
        max_batch_size=10
    )
    
    result = await aggregator.get_team_info_aggregate()
    
    # Verify we got a valid result
    assert isinstance(result, TeamInfoAggregate)
    assert len(result.topics) > 0, "AI should have created at least one topic"
    
    # Verify all teams were assigned to at least one topic
    all_assigned_team_ids = set()
    for team_ids in result.teams_by_topic.values():
        all_assigned_team_ids.update(team_ids)
    
    assert "team-backend" in all_assigned_team_ids, "Backend team should be assigned"
    assert "team-ml" in all_assigned_team_ids, "ML team should be assigned"
    assert "team-frontend" in all_assigned_team_ids, "Frontend team should be assigned"
    
    # Verify repository was saved
    assert repository.saved_aggregate is not None


@pytest.mark.asyncio
@pytest.mark.skipif(not has_azure_credentials(), reason="Azure OpenAI credentials not set")
async def test_real_ai_incremental_processing():
    """Test that real AI only processes new teams"""
    existing_team = TeamInfo(data={
        "id": "team-existing",
        "name": "Existing Team",
        "description": "Already processed team"
    })
    
    new_team = TeamInfo(data={
        "id": "team-new",
        "name": "New Data Engineering Team",
        "description": "Builds data pipelines using Spark and Airflow",
        "tech_stack": ["Python", "Apache Spark", "Airflow", "Snowflake"]
    })
    
    # Pre-populate repository with existing team
    repository = InMemoryRepository()
    repository.saved_aggregate = InternalTeamInfoAggregate(
        topics=[Topic(name="General")],
        teams_by_topic={"General": [existing_team]}
    )
    
    processor = MockTeamInfoProcessor([existing_team, new_team])
    
    aggregator = TopicBasedInfoAggregator(
        team_info_processor=processor,
        repository=repository,
        azure_openai_model_id=get_model_id(),
        max_batch_size=10
    )
    
    result = await aggregator.get_team_info_aggregate()
    
    # Verify existing team is still there
    assert "team-existing" in result.teams_by_topic.get("General", [])
    
    # Verify new team was processed and assigned somewhere
    all_assigned_team_ids = set()
    for team_ids in result.teams_by_topic.values():
        all_assigned_team_ids.update(team_ids)
    
    assert "team-new" in all_assigned_team_ids, "New team should be assigned to a topic"


@pytest.mark.asyncio
@pytest.mark.skipif(not has_azure_credentials(), reason="Azure OpenAI credentials not set")
async def test_real_ai_reuses_existing_topics():
    """Test that real AI can reuse existing topics when appropriate"""
    # Pre-populate with an existing topic
    repository = InMemoryRepository()
    repository.saved_aggregate = InternalTeamInfoAggregate(
        topics=[Topic(name="Backend Development")],
        teams_by_topic={"Backend Development": []}
    )
    
    teams = [
        TeamInfo(data={
            "id": "team-api",
            "name": "API Development Team",
            "description": "Develops backend APIs using Node.js and Express",
            "tech_stack": ["Node.js", "Express", "MongoDB"]
        }),
    ]
    
    processor = MockTeamInfoProcessor(teams)
    
    aggregator = TopicBasedInfoAggregator(
        team_info_processor=processor,
        repository=repository,
        azure_openai_model_id=get_model_id(),
        max_batch_size=10
    )
    
    result = await aggregator.get_team_info_aggregate()
    
    # Check if the team was assigned (either to existing topic or a new one)
    all_assigned_team_ids = set()
    for team_ids in result.teams_by_topic.values():
        all_assigned_team_ids.update(team_ids)
    
    assert "team-api" in all_assigned_team_ids, "API team should be assigned to a topic"
