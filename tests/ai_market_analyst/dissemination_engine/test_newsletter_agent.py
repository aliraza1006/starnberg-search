"""
Tests for the NewsletterAgent class.

Tests cover prompt preparation, agent creation, and team processing.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from ai_market_analyst.domain.data.collected_information import RelevantInfo, RelevanceLogic
from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.domain.data.team_newsletter import TeamNewsletter
from ai_market_analyst.dissemination_engine.newsletter_writer import NewsletterAgent


class TestNewsletterAgentInitialization:
    """Test NewsletterAgent initialization"""

    def test_agent_initialization(self):
        """Test that NewsletterAgent initializes correctly"""
        agent = NewsletterAgent()

        assert hasattr(agent, 'process_team')
        assert hasattr(agent, '_prepare_prompt')
        assert hasattr(agent, '_create_agent')
        assert hasattr(agent, '_send_out_email')


class TestPreparePrompt:
    """Test the _prepare_prompt method"""

    @pytest.fixture
    def sample_team(self):
        """Create a sample team for testing"""
        return TeamInfo(data={
            'team_id': 'backend-team',
            'topics': ['Python', 'Databases', 'API Design'],
            'interests': ['Performance', 'Security']
        })

    @pytest.fixture
    def sample_info(self):
        """Create sample information items"""
        return [
            RelevantInfo(
                tagline="Python 3.14 Released",
                source="https://python.org/news",
                relevance_logic=RelevanceLogic(
                    reason="Major Python release",
                    relevant_topics=["Python", "Performance"]
                )
            ),
            RelevantInfo(
                tagline="New PostgreSQL Features",
                source="https://postgresql.org",
                relevance_logic=RelevanceLogic(
                    reason="Database improvements",
                    relevant_topics=["Databases", "PostgreSQL"]
                )
            ),
            RelevantInfo(
                tagline="React 19 Released",
                source="https://react.dev",
                relevance_logic=RelevanceLogic(
                    reason="Frontend framework update",
                    relevant_topics=["React", "Frontend"]
                )
            )
        ]

    @pytest.mark.asyncio
    async def test_prepare_prompt_includes_team_info(self, sample_team, sample_info):
        """Test that prompt includes all team information"""
        agent = NewsletterAgent()
        prompt = await agent._prepare_prompt(sample_team, sample_info)

        # Check team info is included
        assert 'backend-team' in prompt
        assert 'Python' in prompt
        assert 'Databases' in prompt
        assert 'API Design' in prompt
        assert 'Performance' in prompt
        assert 'Security' in prompt

    @pytest.mark.asyncio
    async def test_prepare_prompt_includes_all_information(self, sample_team, sample_info):
        """Test that prompt includes ALL information items"""
        agent = NewsletterAgent()
        prompt = await agent._prepare_prompt(sample_team, sample_info)

        # Check all info items are included
        assert 'Python 3.14 Released' in prompt
        assert 'New PostgreSQL Features' in prompt
        assert 'React 19 Released' in prompt

        # Check sources
        assert 'https://python.org/news' in prompt
        assert 'https://postgresql.org' in prompt
        assert 'https://react.dev' in prompt

    @pytest.mark.asyncio
    async def test_prepare_prompt_includes_task_instructions(self, sample_team, sample_info):
        """Test that prompt includes clear task instructions"""
        agent = NewsletterAgent()
        prompt = await agent._prepare_prompt(sample_team, sample_info)

        assert '_write_email' in prompt
        assert 'Analyze' in prompt or 'analyze' in prompt
        assert 'relevant' in prompt

    @pytest.mark.asyncio
    async def test_prepare_prompt_with_empty_info_list(self, sample_team):
        """Test that prompt handles empty information list gracefully"""
        agent = NewsletterAgent()
        prompt = await agent._prepare_prompt(sample_team, [])

        # Should still include team context
        assert 'backend-team' in prompt
        assert 'Python' in prompt

        # Should have the task instructions even with no info
        assert '_write_email' in prompt
        assert 'Available Information' in prompt

    @pytest.mark.asyncio
    async def test_prepare_prompt_with_missing_team_keys(self):
        """Test that prompt handles team with missing keys gracefully"""
        incomplete_team = TeamInfo(data={'team_id': 'incomplete-team'})
        # Missing 'topics' and 'interests' keys

        agent = NewsletterAgent()
        info = [
            RelevantInfo(
                tagline="Test Info",
                source="https://test.com",
                relevance_logic=RelevanceLogic(
                    reason="Test reason",
                    relevant_topics=["Testing"]
                )
            )
        ]

        prompt = await agent._prepare_prompt(incomplete_team, info)

        # Should handle missing keys with defaults
        assert 'incomplete-team' in prompt
        assert 'Not specified' in prompt  # Default when topics/interests missing

    @pytest.mark.asyncio
    async def test_prepare_prompt_with_empty_team_data(self):
        """Test that prompt handles empty team data dict"""
        empty_team = TeamInfo(data={})

        agent = NewsletterAgent()
        info = [
            RelevantInfo(
                tagline="Test Info",
                source="https://test.com",
                relevance_logic=RelevanceLogic(
                    reason="Test reason",
                    relevant_topics=["Testing"]
                )
            )
        ]

        prompt = await agent._prepare_prompt(empty_team, info)

        # Should use 'unknown' as default team_id
        assert 'unknown' in prompt
        assert '_write_email' in prompt

    @pytest.mark.asyncio
    async def test_prepare_prompt_with_single_info_item(self, sample_team):
        """Test prompt generation with exactly one info item"""
        agent = NewsletterAgent()
        single_info = [
            RelevantInfo(
                tagline="Single Item",
                source="https://single.com",
                relevance_logic=RelevanceLogic(
                    reason="Only reason",
                    relevant_topics=["Python"]
                )
            )
        ]

        prompt = await agent._prepare_prompt(sample_team, single_info)

        assert 'Single Item' in prompt
        assert 'Item 1' in prompt
        # Should NOT have Item 2
        assert 'Item 2' not in prompt

    @pytest.mark.asyncio
    async def test_prepare_prompt_with_many_info_items(self, sample_team):
        """Test prompt generation with many info items"""
        agent = NewsletterAgent()
        many_info = [
            RelevantInfo(
                tagline=f"Info Item {i}",
                source=f"https://source{i}.com",
                relevance_logic=RelevanceLogic(
                    reason=f"Reason {i}",
                    relevant_topics=[f"Topic{i}"]
                )
            )
            for i in range(20)
        ]

        prompt = await agent._prepare_prompt(sample_team, many_info)

        # Should include all 20 items
        assert 'Item 20' in prompt
        assert 'Info Item 19' in prompt
        assert 'https://source0.com' in prompt


class TestPromptFormatting:
    """Test specific prompt formatting behaviors"""

    @pytest.fixture
    def agent(self):
        return NewsletterAgent()

    @pytest.mark.asyncio
    async def test_prompt_structure_has_required_sections(self, agent):
        """Test that prompt has all required sections"""
        team = TeamInfo(data={
            'team_id': 'test-team',
            'topics': ['Python'],
            'interests': ['Testing']
        })
        info = [
            RelevantInfo(
                tagline="Test",
                source="https://test.com",
                relevance_logic=RelevanceLogic(
                    reason="Testing",
                    relevant_topics=["Python"]
                )
            )
        ]

        prompt = await agent._prepare_prompt(team, info)

        # Check required sections exist
        assert '# Task:' in prompt
        assert '## Team Context' in prompt
        assert '## Available Information' in prompt
        assert '## Your Task' in prompt

    @pytest.mark.asyncio
    async def test_prompt_info_items_are_numbered(self, agent):
        """Test that information items are properly numbered"""
        team = TeamInfo(data={'team_id': 'test', 'topics': [], 'interests': []})
        info = [
            RelevantInfo(
                tagline=f"Item {i}",
                source=f"https://item{i}.com",
                relevance_logic=RelevanceLogic(reason=f"Reason {i}", relevant_topics=[])
            )
            for i in range(5)
        ]

        prompt = await agent._prepare_prompt(team, info)

        assert '### Item 1' in prompt
        assert '### Item 2' in prompt
        assert '### Item 3' in prompt
        assert '### Item 4' in prompt
        assert '### Item 5' in prompt


class TestProcessTeam:
    """Test the process_team method"""

    @pytest.fixture
    def sample_team(self):
        return TeamInfo(data={
            'team_id': 'backend-team',
            'topics': ['Python', 'Databases'],
            'interests': ['Performance']
        })

    @pytest.fixture
    def sample_info(self):
        return [
            RelevantInfo(
                tagline="Python 3.14 Released",
                source="https://python.org/news",
                relevance_logic=RelevanceLogic(
                    reason="Major Python release",
                    relevant_topics=["Python"]
                )
            )
        ]

    @pytest.mark.asyncio
    async def test_process_team_returns_list(self, sample_team, sample_info):
        """Test that process_team returns a list of TeamNewsletter"""
        agent = NewsletterAgent()

        with patch.object(agent, '_create_agent') as mock_create:
            mock_agent = AsyncMock()
            mock_agent.arun = AsyncMock(return_value=Mock(content="Done"))
            mock_create.return_value = mock_agent

            result = await agent.process_team(sample_team, sample_info)

            assert isinstance(result, list)

    @pytest.mark.asyncio
    async def test_process_team_calls_agent_arun(self, sample_team, sample_info):
        """Test that process_team calls the agent's arun method"""
        agent = NewsletterAgent()

        with patch.object(agent, '_create_agent') as mock_create:
            mock_agent = AsyncMock()
            mock_agent.arun = AsyncMock(return_value=Mock(content="Done"))
            mock_create.return_value = mock_agent

            await agent.process_team(sample_team, sample_info)

            mock_agent.arun.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_team_with_empty_info_list(self, sample_team):
        """Test process_team with no information"""
        agent = NewsletterAgent()

        with patch.object(agent, '_create_agent') as mock_create:
            mock_agent = AsyncMock()
            mock_agent.arun = AsyncMock(return_value=Mock(content="No relevant info"))
            mock_create.return_value = mock_agent

            result = await agent.process_team(sample_team, [])

            assert isinstance(result, list)


class TestCreateAgent:
    """Test the _create_agent method"""

    @pytest.mark.asyncio
    async def test_create_agent_returns_agent(self):
        """Test that _create_agent returns an Agent instance"""
        agent = NewsletterAgent()

        async def dummy_tool():
            pass

        result = await agent._create_agent([dummy_tool])

        # Should return an Agent object
        assert result is not None
        assert hasattr(result, 'arun')

    @pytest.mark.asyncio
    async def test_create_agent_includes_tools(self):
        """Test that _create_agent includes the provided tools"""
        agent = NewsletterAgent()

        async def test_tool():
            """A test tool"""
            pass

        result = await agent._create_agent([test_tool])

        # The agent should have tools configured
        assert result.tools is not None
        assert len(result.tools) == 1
