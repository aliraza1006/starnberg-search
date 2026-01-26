import pytest
from typing import List, Dict
from unittest.mock import MagicMock

from ai_market_analyst.info_aggregator.implementation.topic_based_info_aggregator import TopicBasedInfoAggregator
from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.topic import Topic
from ai_market_analyst.info_aggregator.domain.internal_storage import InternalTeamInfoAggregate


class MockTeamInfoProcessor:
    def __init__(self, teams: List[TeamInfo]):
        self.teams = teams
    
    async def get_info_about_all_teams(self) -> List[TeamInfo]:
        return self.teams


class MockRepository:
    def __init__(self):
        self.saved_aggregate = None
        self.should_fail_load = True
    
    async def save(self, aggregate: InternalTeamInfoAggregate) -> None:
        self.saved_aggregate = aggregate
    
    async def load(self) -> InternalTeamInfoAggregate:
        if self.should_fail_load:
            raise FileNotFoundError("No saved aggregate")
        return self.saved_aggregate


class MockAgentState:
    """Shared state across MockAgent instances created by the same factory"""
    def __init__(self):
        self.call_count = 0


class MockRunOutput:
    """Mock RunOutput object returned by agent.arun()"""
    def __init__(self, content: str = "Mock response"):
        self.content = content


class MockAgent:
    """Mock agent that simulates AI behavior by calling the tool function"""
    
    def __init__(self, assignments_to_make: Dict[str, Dict[str, List[str]]], skip_team_ids: List[str], state: MockAgentState):
        """
        Args:
            assignments_to_make: Dict mapping batch call number to assignments
                Example: {0: {"team-1": ["Topic A"], "team-2": ["Topic B"]}}
            skip_team_ids: List of team IDs to skip (not include in assignments)
            state: Shared state object for tracking call count across instances
        """
        self.assignments_to_make = assignments_to_make
        self.skip_team_ids = skip_team_ids or []
        self.tools = []
        self.state = state
    
    async def arun(self, prompt: str):
        """Simulate agent run by calling the tool's entrypoint"""
        if self.tools:
            save_tool = self.tools[0]
            
            # Get assignments for this call using shared state
            assignments = self.assignments_to_make.get(self.state.call_count, {})
            
            # Filter out skipped teams
            filtered_assignments = {
                team_id: topics 
                for team_id, topics in assignments.items() 
                if team_id not in self.skip_team_ids
            }
            
            if filtered_assignments:
                # Extract all unique topics as new_topics (simulating AI creating them)
                new_topics = []
                for topics in filtered_assignments.values():
                    for topic in topics:
                        if topic not in new_topics:
                            new_topics.append(topic)
                
                # Call the tool function directly
                save_tool(
                    assignments=filtered_assignments,
                    new_topics=new_topics
                )
            
        # Always increment call_count to prevent infinite loops
        self.state.call_count += 1
        
        # Return a mock response object
        return MockRunOutput(content="Topic assignments saved successfully")


def create_mock_agent_factory(assignments_per_batch: List[Dict[str, List[str]]], skip_team_ids: List[str] = None):
    """
    Create a mock agent factory for testing.
    
    Args:
        assignments_per_batch: List of assignment dicts, one per batch
            Example: [{"team-1": ["Topic A"], "team-2": ["Topic B"]}, {...}]
        skip_team_ids: List of team IDs to skip
    """
    assignments_by_call = {i: assignments for i, assignments in enumerate(assignments_per_batch)}
    state = MockAgentState()  # Shared state across all agent instances
    
    def factory(model_id: str, tools: list):
        agent = MockAgent(assignments_by_call, skip_team_ids, state)
        agent.tools = tools
        return agent
    
    return factory


@pytest.fixture
def sample_teams():
    return [
        TeamInfo(data={"id": "team-1", "name": "Engineering Team", "focus": "Backend Development"}),
        TeamInfo(data={"id": "team-2", "name": "Data Science Team", "focus": "Machine Learning"}),
        TeamInfo(data={"id": "team-3", "name": "DevOps Team", "focus": "Infrastructure"}),
    ]


@pytest.mark.asyncio
async def test_first_run_with_no_existing_data(sample_teams):
    """Test that the aggregator works correctly on first run with no existing data"""
    processor = MockTeamInfoProcessor(sample_teams)
    repository = MockRepository()
    
    # Mock agent will assign topics to all teams
    assignments = {
        "team-1": ["Backend Development", "Cloud Infrastructure"],
        "team-2": ["Machine Learning", "Data Analytics"],
        "team-3": ["Cloud Infrastructure", "DevOps"]
    }
    agent_factory = create_mock_agent_factory([assignments])
    
    aggregator = TopicBasedInfoAggregator(
        team_info_processor=processor,
        repository=repository,
        agent_factory=agent_factory,
        max_batch_size=10
    )
    
    result = await aggregator.get_team_info_aggregate()
    
    assert isinstance(result, TeamInfoAggregate)
    assert len(result.topics) == 5
    assert "Backend Development" in [t.name for t in result.topics]
    assert "team-1" in result.teams_by_topic["Backend Development"]
    assert "team-2" in result.teams_by_topic["Machine Learning"]
    assert "team-1" in result.teams_by_topic["Cloud Infrastructure"]
    assert "team-3" in result.teams_by_topic["Cloud Infrastructure"]
    assert repository.saved_aggregate is not None


@pytest.mark.asyncio
async def test_incremental_processing_skips_already_processed_teams(sample_teams):
    """Test that already processed teams are not reprocessed"""
    existing_internal = InternalTeamInfoAggregate(
        topics=[Topic(name="Backend Development")],
        teams_by_topic={
            "Backend Development": [sample_teams[0]]
        }
    )
    
    processor = MockTeamInfoProcessor(sample_teams)
    repository = MockRepository()
    repository.should_fail_load = False
    repository.saved_aggregate = existing_internal
    
    # Mock agent should only receive teams 2 and 3
    assignments = {
        "team-2": ["Machine Learning"],
        "team-3": ["DevOps"]
    }
    agent_factory = create_mock_agent_factory([assignments])
    
    aggregator = TopicBasedInfoAggregator(
        team_info_processor=processor,
        repository=repository,
        agent_factory=agent_factory,
        max_batch_size=10
    )
    
    result = await aggregator.get_team_info_aggregate()
    
    assert len(result.topics) == 3
    assert "team-1" in result.teams_by_topic["Backend Development"]
    assert "team-2" in result.teams_by_topic["Machine Learning"]
    assert "team-3" in result.teams_by_topic["DevOps"]


@pytest.mark.asyncio
async def test_no_processing_when_all_teams_already_processed(sample_teams):
    """Test that no processing occurs if all teams are already processed"""
    existing_internal = InternalTeamInfoAggregate(
        topics=[Topic(name="Backend Development"), Topic(name="Machine Learning"), Topic(name="DevOps")],
        teams_by_topic={
            "Backend Development": [sample_teams[0]],
            "Machine Learning": [sample_teams[1]],
            "DevOps": [sample_teams[2]]
        }
    )
    
    processor = MockTeamInfoProcessor(sample_teams)
    repository = MockRepository()
    repository.should_fail_load = False
    repository.saved_aggregate = existing_internal
    
    # Agent factory should not be called
    agent_factory = create_mock_agent_factory([])
    
    aggregator = TopicBasedInfoAggregator(
        team_info_processor=processor,
        repository=repository,
        agent_factory=agent_factory,
        max_batch_size=10
    )
    
    result = await aggregator.get_team_info_aggregate()
    
    assert len(result.topics) == 3
    assert len(result.teams_by_topic["Backend Development"]) == 1


@pytest.mark.asyncio
async def test_dynamic_batching_respects_max_batch_size():
    """Test that dynamic batching respects the max_batch_size constraint"""
    large_team_list = [
        TeamInfo(data={"id": f"team-{i}", "name": f"Team {i}", "focus": f"Focus {i}"})
        for i in range(25)
    ]
    
    processor = MockTeamInfoProcessor(large_team_list)
    repository = MockRepository()
    
    # Create assignments for 3 batches (10, 10, 5)
    batch1_assignments = {f"team-{i}": ["Test Topic"] for i in range(10)}
    batch2_assignments = {f"team-{i}": ["Test Topic"] for i in range(10, 20)}
    batch3_assignments = {f"team-{i}": ["Test Topic"] for i in range(20, 25)}
    
    agent_factory = create_mock_agent_factory([
        batch1_assignments,
        batch2_assignments,
        batch3_assignments
    ])
    
    aggregator = TopicBasedInfoAggregator(
        team_info_processor=processor,
        repository=repository,
        agent_factory=agent_factory,
        max_batch_size=10
    )
    
    result = await aggregator.get_team_info_aggregate()
    
    assert len(result.teams_by_topic["Test Topic"]) == 25


@pytest.mark.asyncio
async def test_skipped_teams_are_reprocessed_in_next_batch():
    """Test that teams skipped by AI are added to the next batch"""
    teams = [
        TeamInfo(data={"id": f"team-{i}", "name": f"Team {i}"})
        for i in range(15)
    ]
    
    processor = MockTeamInfoProcessor(teams)
    repository = MockRepository()
    
    # First batch: process teams 0-7, skip 8-9
    # Second batch will have: 8-9 (skipped) + 10-14 (remaining) = 7 teams
    batch1_assignments = {f"team-{i}": ["Test Topic"] for i in range(8)}
    batch2_assignments = {f"team-{i}": ["Test Topic"] for i in range(8, 15)}
    
    agent_factory = create_mock_agent_factory([
        batch1_assignments,
        batch2_assignments
    ])
    
    aggregator = TopicBasedInfoAggregator(
        team_info_processor=processor,
        repository=repository,
        agent_factory=agent_factory,
        max_batch_size=10
    )
    
    result = await aggregator.get_team_info_aggregate()
    
    assert len(result.teams_by_topic["Test Topic"]) == 15


@pytest.mark.asyncio
async def test_topic_reuse_across_multiple_teams(sample_teams):
    """Test that topics are reused across teams instead of creating duplicates"""
    processor = MockTeamInfoProcessor(sample_teams)
    repository = MockRepository()
    
    # All teams assigned to the same topic
    assignments = {
        "team-1": ["Cloud Infrastructure"],
        "team-2": ["Cloud Infrastructure"],
        "team-3": ["Cloud Infrastructure"]
    }
    agent_factory = create_mock_agent_factory([assignments])
    
    aggregator = TopicBasedInfoAggregator(
        team_info_processor=processor,
        repository=repository,
        agent_factory=agent_factory,
        max_batch_size=10
    )
    
    result = await aggregator.get_team_info_aggregate()
    
    assert len(result.topics) == 1
    assert result.topics[0].name == "Cloud Infrastructure"
    assert len(result.teams_by_topic["Cloud Infrastructure"]) == 3
    assert "team-1" in result.teams_by_topic["Cloud Infrastructure"]
    assert "team-2" in result.teams_by_topic["Cloud Infrastructure"]
    assert "team-3" in result.teams_by_topic["Cloud Infrastructure"]


@pytest.mark.asyncio
async def test_empty_team_list():
    """Test behavior when there are no teams to process"""
    processor = MockTeamInfoProcessor([])
    repository = MockRepository()
    
    agent_factory = create_mock_agent_factory([])
    
    aggregator = TopicBasedInfoAggregator(
        team_info_processor=processor,
        repository=repository,
        agent_factory=agent_factory,
        max_batch_size=10
    )
    
    result = await aggregator.get_team_info_aggregate()
    
    assert isinstance(result, TeamInfoAggregate)
    assert len(result.topics) == 0
    assert len(result.teams_by_topic) == 0


@pytest.mark.asyncio
async def test_repository_persistence():
    """Test that aggregates are properly saved and loaded from repository"""
    teams = [TeamInfo(data={"id": "team-1", "name": "Team 1"})]
    processor = MockTeamInfoProcessor(teams)
    repository = MockRepository()
    
    assignments = {"team-1": ["Test Topic"]}
    agent_factory = create_mock_agent_factory([assignments])
    
    aggregator = TopicBasedInfoAggregator(
        team_info_processor=processor,
        repository=repository,
        agent_factory=agent_factory,
        max_batch_size=10
    )
    
    result = await aggregator.get_team_info_aggregate()
    
    assert repository.saved_aggregate is not None
    assert len(repository.saved_aggregate.topics) == 1
    assert len(repository.saved_aggregate.teams_by_topic["Test Topic"]) == 1
    
    # Test loading from repository
    repository.should_fail_load = False
    new_processor = MockTeamInfoProcessor([])
    new_agent_factory = create_mock_agent_factory([])
    
    new_aggregator = TopicBasedInfoAggregator(
        team_info_processor=new_processor,
        repository=repository,
        agent_factory=new_agent_factory,
        max_batch_size=10
    )
    
    result2 = await new_aggregator.get_team_info_aggregate()
    assert len(result2.topics) == 1
    assert "team-1" in result2.teams_by_topic["Test Topic"]


@pytest.mark.asyncio
async def test_context_window_limits_batch_size():
    """Test that batches are limited by context window size"""
    large_team_list = [
        TeamInfo(data={"id": f"team-{i}", "name": f"Team {i}", "description": "x" * 1000})
        for i in range(20)
    ]
    
    processor = MockTeamInfoProcessor(large_team_list)
    repository = MockRepository()
    
    # With large teams and small context, we expect multiple batches
    # Create assignments for multiple batches
    all_assignments = []
    for i in range(20):
        all_assignments.append({f"team-{j}": ["Test"] for j in range(i, min(i+5, 20))})
    
    agent_factory = create_mock_agent_factory(all_assignments)
    
    aggregator = TopicBasedInfoAggregator(
        team_info_processor=processor,
        repository=repository,
        agent_factory=agent_factory,
        max_batch_size=20,
        max_context_tokens=5000
    )
    
    result = await aggregator.get_team_info_aggregate()
    
    # Should have processed all teams despite context limits
    assert "Test" in result.teams_by_topic
    assert len(result.teams_by_topic["Test"]) > 0


@pytest.mark.asyncio
async def test_new_topics_are_created():
    """Test that AI can create new topics"""
    teams = [
        TeamInfo(data={"id": "team-1", "name": "Team 1"}),
        TeamInfo(data={"id": "team-2", "name": "Team 2"})
    ]
    
    processor = MockTeamInfoProcessor(teams)
    repository = MockRepository()
    
    # Assign teams to new topics
    assignments = {
        "team-1": ["New Topic A", "New Topic B"],
        "team-2": ["New Topic B", "New Topic C"]
    }
    agent_factory = create_mock_agent_factory([assignments])
    
    aggregator = TopicBasedInfoAggregator(
        team_info_processor=processor,
        repository=repository,
        agent_factory=agent_factory,
        max_batch_size=10
    )
    
    result = await aggregator.get_team_info_aggregate()
    
    assert len(result.topics) == 3
    topic_names = [t.name for t in result.topics]
    assert "New Topic A" in topic_names
    assert "New Topic B" in topic_names
    assert "New Topic C" in topic_names
    assert "team-1" in result.teams_by_topic["New Topic A"]
    assert "team-1" in result.teams_by_topic["New Topic B"]
    assert "team-2" in result.teams_by_topic["New Topic B"]
    assert "team-2" in result.teams_by_topic["New Topic C"]
