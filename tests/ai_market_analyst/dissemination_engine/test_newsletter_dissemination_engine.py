"""
Tests for the NewsletterDisseminationEngine orchestrator.

Tests cover initialization, team processing orchestration, and error handling.
"""

from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

from ai_market_analyst.dissemination_engine.dissemination_engine import NewsletterDisseminationEngine
from ai_market_analyst.dissemination_engine.newsletter_writer import NewsletterAgent
from ai_market_analyst.domain.data.collected_information import RelevanceLogic, RelevantInfo
from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut
from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.domain.data.team_newsletter import TeamNewsletter


def create_mock_info_aggregator(teams_by_topic: dict):
    """Helper to create a mock info_aggregator with given teams_by_topic mapping."""
    mock_aggregator = Mock()
    mock_aggregate = Mock()
    mock_aggregate.teams_by_topic = teams_by_topic
    mock_aggregator.get_team_info_aggregate = AsyncMock(return_value=mock_aggregate)
    return mock_aggregator


class TestDisseminationEngineInitialization:
    """Test NewsletterDisseminationEngine initialization"""

    def test_engine_initialization(self):
        """Test that NewsletterDisseminationEngine initializes correctly"""
        mock_team_processor = Mock()
        engine = NewsletterDisseminationEngine(mock_team_processor)

        assert engine._team_info_processor == mock_team_processor
        assert isinstance(engine._newsletter_agent, NewsletterAgent)

    def test_engine_accepts_different_team_processor_types(self):
        """Test that engine works with various team processor implementations"""
        # Test with Mock
        mock_processor = Mock()
        mock_processor.get_info_about_all_teams.return_value = []
        engine1 = NewsletterDisseminationEngine(mock_processor)
        assert engine1._team_info_processor is mock_processor

        # Test with MagicMock
        magic_processor = MagicMock()
        magic_processor.get_info_about_all_teams.return_value = []
        engine2 = NewsletterDisseminationEngine(magic_processor)
        assert engine2._team_info_processor is magic_processor


class TestDisseminate:
    """Test the disseminate method"""

    @pytest.fixture
    def sample_info_to_send(self):
        """Create sample InfoToBeSentOut"""
        return InfoToBeSentOut(
            information=[
                RelevantInfo(
                    tagline="Python 3.14 Released",
                    source="https://python.org/news",
                    relevance_logic=RelevanceLogic(
                        reason="Major Python release",
                        relevant_topics=["Python"]
                    )
                ),
                RelevantInfo(
                    tagline="PostgreSQL 17 Released",
                    source="https://postgresql.org",
                    relevance_logic=RelevanceLogic(
                        reason="Database update",
                        relevant_topics=["Databases"]
                    )
                )
            ]
        )

    @pytest.fixture
    def mock_team_processor(self):
        """Create a mock team processor"""
        processor = Mock()
        processor.get_info_about_all_teams = AsyncMock(return_value=[
            TeamInfo(data={
                'id': 'backend-team',
                'lead_id': 'lead-1',
                'name': 'Backend Team',
                'parents': [],
                'description': 'Backend development team'
            }),
            TeamInfo(data={
                'id': 'frontend-team',
                'lead_id': 'lead-2',
                'name': 'Frontend Team',
                'parents': [],
                'description': 'Frontend development team'
            })
        ])
        return processor

    @pytest.fixture
    def mock_info_aggregator(self):
        """Create a mock info_aggregator that provides topics for teams"""
        return create_mock_info_aggregator({
            'Python': ['backend-team'],
            'Databases': ['backend-team'],
            'React': ['frontend-team'],
            'TypeScript': ['frontend-team']
        })

    @pytest.mark.asyncio
    async def test_disseminate_processes_all_teams(self, sample_info_to_send, mock_team_processor, mock_info_aggregator):
        """Test that disseminate processes all teams"""
        engine = NewsletterDisseminationEngine(mock_team_processor, info_aggregator=mock_info_aggregator)

        # Mock process_team to return a list with one newsletter
        with patch.object(engine._newsletter_agent, 'process_team', new_callable=AsyncMock) as mock_process:
            mock_process.return_value = [TeamNewsletter(team_id="test-team", relevant_info=[], final_content="Test Content")]

            results = await engine.disseminate(sample_info_to_send)

            # Should process 2 teams
            assert mock_process.call_count == 2

    @pytest.mark.asyncio
    async def test_disseminate_returns_list_of_newsletters(self, sample_info_to_send, mock_team_processor, mock_info_aggregator):
        """Test that disseminate returns List[TeamNewsletter]"""
        engine = NewsletterDisseminationEngine(mock_team_processor, info_aggregator=mock_info_aggregator)

        with patch.object(engine._newsletter_agent, 'process_team', new_callable=AsyncMock) as mock_process:
            mock_process.return_value = [TeamNewsletter(team_id="test-team", relevant_info=[], final_content="Test Content")]

            results = await engine.disseminate(sample_info_to_send)

            assert isinstance(results, list)
            for result in results:
                assert isinstance(result, TeamNewsletter)

    @pytest.mark.asyncio
    async def test_disseminate_passes_all_info_to_agent(self, sample_info_to_send, mock_team_processor, mock_info_aggregator):
        """Test that ALL information is passed to the agent for each team"""
        engine = NewsletterDisseminationEngine(mock_team_processor, info_aggregator=mock_info_aggregator)

        with patch.object(engine._newsletter_agent, 'process_team', new_callable=AsyncMock) as mock_process:
            mock_process.return_value = []

            await engine.disseminate(sample_info_to_send)

            # Check that both calls received the same full list of info
            call_args_list = mock_process.call_args_list
            for call_args in call_args_list:
                all_info = call_args[0][1]  # Second argument is all_info
                assert len(all_info) == 2  # All info items passed

    @pytest.mark.asyncio
    async def test_disseminate_extends_results(self, sample_info_to_send, mock_team_processor, mock_info_aggregator):
        """Test that results from multiple teams are combined"""
        engine = NewsletterDisseminationEngine(mock_team_processor, info_aggregator=mock_info_aggregator)

        with patch.object(engine._newsletter_agent, 'process_team', new_callable=AsyncMock) as mock_process:
            # Each team returns 2 newsletters
            mock_process.return_value = [
                TeamNewsletter(team_id="test-team", relevant_info=[], final_content="Newsletter 1 Content"),
                TeamNewsletter(team_id="test-team", relevant_info=[], final_content="Newsletter 2 Content")
            ]

            results = await engine.disseminate(sample_info_to_send)

            # 2 teams * 2 newsletters each = 4 total
            assert len(results) == 4

    @pytest.mark.asyncio
    async def test_disseminate_handles_errors_gracefully(self, sample_info_to_send, mock_team_processor, mock_info_aggregator):
        """Test that disseminate handles errors without stopping"""
        engine = NewsletterDisseminationEngine(mock_team_processor, info_aggregator=mock_info_aggregator)

        with patch.object(engine._newsletter_agent, 'process_team', new_callable=AsyncMock) as mock_process:
            # First team succeeds, second fails
            mock_process.side_effect = [
                [TeamNewsletter(team_id="backend-team", relevant_info=[], final_content="Success Content")],
                Exception("Agent error")
            ]

            results = await engine.disseminate(sample_info_to_send)

            # Should have result from first team only (error is caught and printed)
            assert len(results) == 1
            assert "Success" in results[0].final_content

    @pytest.mark.asyncio
    async def test_disseminate_with_empty_teams_list(self, sample_info_to_send):
        """Test disseminate when no teams are available"""
        empty_team_processor = Mock()
        empty_team_processor.get_info_about_all_teams = AsyncMock(return_value=[])

        engine = NewsletterDisseminationEngine(empty_team_processor)

        with patch.object(engine._newsletter_agent, 'process_team', new_callable=AsyncMock) as mock_process:
            results = await engine.disseminate(sample_info_to_send)

            # Should return empty list
            assert results == []
            # Agent should never be called
            mock_process.assert_not_called()

    @pytest.mark.asyncio
    async def test_disseminate_with_empty_info_list(self, mock_team_processor, mock_info_aggregator):
        """Test disseminate when no information is available"""
        empty_info = InfoToBeSentOut(information=[])

        engine = NewsletterDisseminationEngine(mock_team_processor, info_aggregator=mock_info_aggregator)

        with patch.object(engine._newsletter_agent, 'process_team', new_callable=AsyncMock) as mock_process:
            mock_process.return_value = []

            results = await engine.disseminate(empty_info)

            # Should still process all teams
            assert mock_process.call_count == 2
            # Agent should be called with empty info list
            for call_args in mock_process.call_args_list:
                all_info = call_args[0][1]
                assert all_info == []

    @pytest.mark.asyncio
    async def test_disseminate_all_teams_fail(self, sample_info_to_send, mock_team_processor, mock_info_aggregator):
        """Test disseminate when all teams fail"""
        engine = NewsletterDisseminationEngine(mock_team_processor, info_aggregator=mock_info_aggregator)

        with patch.object(engine._newsletter_agent, 'process_team', new_callable=AsyncMock) as mock_process:
            mock_process.side_effect = Exception("Agent crashed")

            results = await engine.disseminate(sample_info_to_send)

            # Should return empty list (errors are caught)
            assert results == []

    @pytest.mark.asyncio
    async def test_disseminate_team_processor_raises_exception(self, sample_info_to_send):
        """Test disseminate when team_processor.get_info_about_all_teams() raises exception"""
        failing_processor = Mock()
        failing_processor.get_info_about_all_teams = AsyncMock(side_effect=Exception("Database connection failed"))

        engine = NewsletterDisseminationEngine(failing_processor)

        # Should propagate the exception
        with pytest.raises(Exception) as exc_info:
            await engine.disseminate(sample_info_to_send)

        assert "Database connection failed" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_disseminate_with_single_team(self, sample_info_to_send):
        """Test disseminate with exactly one team"""
        single_team_processor = Mock()
        single_team_processor.get_info_about_all_teams = AsyncMock(return_value=[
            TeamInfo(data={
                'id': 'solo-team',
                'lead_id': 'lead-solo',
                'name': 'Solo Team',
                'parents': [],
                'description': 'Solo team'
            })
        ])
        solo_info_aggregator = create_mock_info_aggregator({'Solo': ['solo-team']})

        engine = NewsletterDisseminationEngine(single_team_processor, info_aggregator=solo_info_aggregator)

        with patch.object(engine._newsletter_agent, 'process_team', new_callable=AsyncMock) as mock_process:
            mock_process.return_value = [TeamNewsletter(team_id="solo-team", relevant_info=[], final_content="Solo Newsletter Content")]

            results = await engine.disseminate(sample_info_to_send)

            assert len(results) == 1
            assert "Solo Newsletter" in results[0].final_content

    @pytest.mark.asyncio
    async def test_disseminate_with_many_teams(self, sample_info_to_send):
        """Test disseminate with many teams"""
        many_teams_processor = Mock()
        many_teams_processor.get_info_about_all_teams = AsyncMock(return_value=[
            TeamInfo(data={
                'id': f'team-{i}',
                'lead_id': f'lead-{i}',
                'name': f'Team {i}',
                'parents': [],
                'description': f'Team {i} description'
            })
            for i in range(50)
        ])
        # Create topics mapping for all 50 teams
        many_teams_by_topic = {f'Topic{i}': [f'team-{i}'] for i in range(50)}
        many_info_aggregator = create_mock_info_aggregator(many_teams_by_topic)

        engine = NewsletterDisseminationEngine(many_teams_processor, info_aggregator=many_info_aggregator)

        with patch.object(engine._newsletter_agent, 'process_team', new_callable=AsyncMock) as mock_process:
            mock_process.return_value = [TeamNewsletter(team_id="test-team", relevant_info=[], final_content="Test Content")]

            results = await engine.disseminate(sample_info_to_send)

            assert len(results) == 50
            assert mock_process.call_count == 50

    @pytest.mark.asyncio
    async def test_disseminate_when_agent_returns_empty_list(self, sample_info_to_send, mock_team_processor, mock_info_aggregator):
        """Test disseminate when agent returns empty list (no relevant info for team)"""
        engine = NewsletterDisseminationEngine(mock_team_processor, info_aggregator=mock_info_aggregator)

        with patch.object(engine._newsletter_agent, 'process_team', new_callable=AsyncMock) as mock_process:
            mock_process.return_value = []

            results = await engine.disseminate(sample_info_to_send)

            # Should process all teams but have no newsletters
            assert mock_process.call_count == 2
            assert results == []


class TestTeamProcessorCompatibility:
    """Test compatibility with team_info_processor interface"""

    @pytest.mark.asyncio
    async def test_dissemination_engine_with_interface_method_name(self):
        """Test that engine works with get_info_about_all_teams() method"""
        # Create mock that follows the actual TeamInfoProcessor interface
        mock_processor = Mock(spec=['get_info_about_all_teams'])
        mock_processor.get_info_about_all_teams = AsyncMock(return_value=[
            TeamInfo(data={
                'id': 'interface-team',
                'lead_id': 'lead-interface',
                'name': 'Interface Team',
                'parents': [],
                'description': 'Interface team'
            })
        ])
        mock_info_aggregator = create_mock_info_aggregator({'Python': ['interface-team']})

        info = InfoToBeSentOut(
            information=[
                RelevantInfo(
                    tagline="Test Info",
                    source="https://test.com",
                    relevance_logic=RelevanceLogic(
                        reason="Test",
                        relevant_topics=["Python"]
                    )
                )
            ]
        )

        engine = NewsletterDisseminationEngine(mock_processor, info_aggregator=mock_info_aggregator)

        with patch.object(engine._newsletter_agent, 'process_team', new_callable=AsyncMock) as mock_process:
            mock_process.return_value = [TeamNewsletter(team_id="interface-team", relevant_info=[], final_content="Test Content")]

            results = await engine.disseminate(info)

        # Verify it called the interface method
        mock_processor.get_info_about_all_teams.assert_called_once()
        assert len(results) == 1

    @pytest.mark.asyncio
    async def test_dissemination_engine_requires_correct_interface_method(self):
        """Test that engine requires get_info_about_all_teams() method"""
        # Create mock without the required method
        mock_processor = Mock(spec=['some_other_method'])
        mock_info_aggregator = create_mock_info_aggregator({'Python': ['some-team']})

        info = InfoToBeSentOut(
            information=[
                RelevantInfo(
                    tagline="Test Info",
                    source="https://test.com",
                    relevance_logic=RelevanceLogic(
                        reason="Test",
                        relevant_topics=["Python"]
                    )
                )
            ]
        )

        engine = NewsletterDisseminationEngine(mock_processor, info_aggregator=mock_info_aggregator)

        # Should raise AttributeError when trying to call missing method
        with pytest.raises(AttributeError):
            await engine.disseminate(info)

    def test_team_info_structure_compatibility(self):
        """Test that TeamInfo structure matches what the engine expects"""
        team = TeamInfo(data={
            'id': 'test-team',
            'lead_id': 'lead-test',
            'name': 'Test Team',
            'parents': ['parent-1'],
            'description': 'A test team'
        })

        # Engine expects to access these fields
        assert team.data.get('id') == 'test-team'
        assert team.data.get('lead_id') == 'lead-test'
        assert team.data.get('name') == 'Test Team'
        assert isinstance(team.data['parents'], list)
        assert team.data.get('description') == 'A test team'
