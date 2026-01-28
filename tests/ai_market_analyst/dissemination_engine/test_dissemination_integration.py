"""
Integration tests for the dissemination engine workflow.

Tests cover the complete flow from InfoToBeSentOut to email file creation.
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut
from ai_market_analyst.domain.data.collected_information import RelevantInfo, RelevanceLogic
from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.domain.data.team_newsletter import TeamNewsletter
from ai_market_analyst.dissemination_engine.newsletter_writer import NewsletterAgent
from ai_market_analyst.dissemination_engine.dissemination_engine import NewsletterDisseminationEngine


def create_mock_info_aggregator(teams_by_topic: dict):
    """Helper to create a mock info_aggregator with given teams_by_topic mapping."""
    mock_aggregator = Mock()
    mock_aggregate = Mock()
    mock_aggregate.teams_by_topic = teams_by_topic
    mock_aggregator.get_team_info_aggregate = AsyncMock(return_value=mock_aggregate)
    return mock_aggregator


@pytest.fixture
def emails_dir(tmp_path):
    """Provide a temporary emails directory for tests"""
    return tmp_path / "emails"


class TestIntegration:
    """Integration tests for the full workflow"""

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_full_workflow_with_mocked_agent(self, emails_dir):
        """Test the complete workflow with mocked agent responses"""
        # Setup data
        info = InfoToBeSentOut(
            information=[
                RelevantInfo(
                    tagline="Test Info",
                    source="https://test.com",
                    relevance_logic=RelevanceLogic(
                        reason="Test reason",
                        relevant_topics=["Testing"]
                    )
                )
            ]
        )

        team_processor = Mock()
        team_processor.get_info_about_all_teams = AsyncMock(return_value=[
            TeamInfo(data={
                'id': 'test-team',
                'lead_id': 'lead-test',
                'name': 'Test Team',
                'parents': [],
                'description': 'Test team'
            })
        ])
        info_aggregator = create_mock_info_aggregator({'Testing': ['test-team']})

        # Create engine
        engine = NewsletterDisseminationEngine(team_processor, info_aggregator=info_aggregator, emails_dir=emails_dir)

        # Mock the agent to call _send_out_email and return TeamNewsletter
        async def mock_process_team(team, all_info):
            await engine._newsletter_agent._send_out_email(
                subject="Test Newsletter",
                content="This is a test email",
                team_id=team.data['id']
            )
            return [TeamNewsletter(
                team_id=team.data['id'],
                relevant_info=all_info,
                final_content="Subject: Test Newsletter\n\nThis is a test email"
            )]

        with patch.object(engine._newsletter_agent, 'process_team', side_effect=mock_process_team):
            results = await engine.disseminate(info)

        # Verify results
        assert len(results) == 1
        assert isinstance(results[0], TeamNewsletter)
        assert "Test Newsletter" in results[0].final_content

        # Verify email was created
        files = list(emails_dir.glob("test-team_*.txt"))
        assert len(files) == 1

        # Verify content
        with open(files[0], 'r') as f:
            content = f.read()
        assert "Subject: Test Newsletter" in content
        assert "This is a test email" in content

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_full_workflow_with_multiple_teams(self, emails_dir):
        """Test complete workflow with multiple teams creating emails"""
        # Setup data
        info = InfoToBeSentOut(
            information=[
                RelevantInfo(
                    tagline="Python Update",
                    source="https://python.org",
                    relevance_logic=RelevanceLogic(
                        reason="Language update",
                        relevant_topics=["Python", "Backend"]
                    )
                ),
                RelevantInfo(
                    tagline="React News",
                    source="https://react.dev",
                    relevance_logic=RelevanceLogic(
                        reason="Frontend framework",
                        relevant_topics=["React", "Frontend"]
                    )
                )
            ]
        )

        team_processor = Mock()
        team_processor.get_info_about_all_teams = AsyncMock(return_value=[
            TeamInfo(data={
                'id': 'alpha-team',
                'lead_id': 'lead-alpha',
                'name': 'Alpha Team',
                'parents': [],
                'description': 'Alpha team'
            }),
            TeamInfo(data={
                'id': 'beta-team',
                'lead_id': 'lead-beta',
                'name': 'Beta Team',
                'parents': [],
                'description': 'Beta team'
            }),
            TeamInfo(data={
                'id': 'gamma-team',
                'lead_id': 'lead-gamma',
                'name': 'Gamma Team',
                'parents': [],
                'description': 'Gamma team'
            })
        ])
        info_aggregator = create_mock_info_aggregator({
            'Python': ['alpha-team'],
            'React': ['beta-team'],
            'DevOps': ['gamma-team']
        })

        engine = NewsletterDisseminationEngine(team_processor, info_aggregator=info_aggregator, emails_dir=emails_dir)

        # Track calls and create emails only for relevant teams
        calls_made = []

        async def mock_process_team(team, all_info):
            team_id = team.data['id']
            calls_made.append(team_id)
            if team_id in ['alpha-team', 'beta-team']:
                await engine._newsletter_agent._send_out_email(
                    subject=f"Newsletter for {team_id}",
                    content=f"Content tailored for {team_id}",
                    team_id=team_id
                )
                return [TeamNewsletter(
                    team_id=team_id,
                    relevant_info=all_info,
                    final_content=f"Subject: Newsletter for {team_id}\n\nContent tailored for {team_id}"
                )]
            return []  # No relevant info for gamma-team

        with patch.object(engine._newsletter_agent, 'process_team', side_effect=mock_process_team):
            results = await engine.disseminate(info)

        # Verify all teams processed
        assert calls_made == ['alpha-team', 'beta-team', 'gamma-team']
        # Only 2 teams had relevant content
        assert len(results) == 2

        # Verify emails created only for relevant teams
        for team_id in ['alpha-team', 'beta-team']:
            files = list(emails_dir.glob(f"{team_id}_*.txt"))
            assert len(files) == 1
        gamma_files = list(emails_dir.glob("gamma-team_*.txt"))
        assert len(gamma_files) == 0

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_workflow_with_partial_failures(self, emails_dir):
        """Test workflow where some teams succeed and some fail"""
        info = InfoToBeSentOut(
            information=[
                RelevantInfo(
                    tagline="Test Info",
                    source="https://test.com",
                    relevance_logic=RelevanceLogic(
                        reason="Test",
                        relevant_topics=["Testing"]
                    )
                )
            ]
        )

        team_processor = Mock()
        team_processor.get_info_about_all_teams = AsyncMock(return_value=[
            TeamInfo(data={'id': 'success-team', 'lead_id': 'lead-s1', 'name': 'Success Team', 'parents': [], 'description': 'Success team'}),
            TeamInfo(data={'id': 'fail-team', 'lead_id': 'lead-f', 'name': 'Fail Team', 'parents': [], 'description': 'Fail team'}),
            TeamInfo(data={'id': 'success2-team', 'lead_id': 'lead-s2', 'name': 'Success2 Team', 'parents': [], 'description': 'Success2 team'})
        ])
        info_aggregator = create_mock_info_aggregator({'Testing': ['success-team', 'fail-team', 'success2-team']})

        engine = NewsletterDisseminationEngine(team_processor, info_aggregator=info_aggregator, emails_dir=emails_dir)

        async def mock_process_team(team, all_info):
            team_id = team.data['id']
            if 'fail' in team_id:
                raise Exception(f"Processing failed for {team_id}")
            await engine._newsletter_agent._send_out_email(
                subject=f"Newsletter for {team_id}",
                content="Success content",
                team_id=team_id
            )
            return [TeamNewsletter(
                team_id=team_id,
                relevant_info=all_info,
                final_content=f"Subject: Newsletter for {team_id}\n\nSuccess content"
            )]

        with patch.object(engine._newsletter_agent, 'process_team', side_effect=mock_process_team):
            results = await engine.disseminate(info)

        # Should have results from successful teams only
        assert len(results) == 2
        team_ids = [r.team_id for r in results]
        assert "success-team" in team_ids
        assert "success2-team" in team_ids

        # Only successful teams should have emails
        success_files = list(emails_dir.glob("success-team_*.txt"))
        success2_files = list(emails_dir.glob("success2-team_*.txt"))
        fail_files = list(emails_dir.glob("fail-team_*.txt"))

        assert len(success_files) == 1
        assert len(success2_files) == 1
        assert len(fail_files) == 0

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_workflow_with_empty_info(self, emails_dir):
        """Test workflow when there's no information to disseminate"""
        empty_info = InfoToBeSentOut(information=[])

        team_processor = Mock()
        team_processor.get_info_about_all_teams = AsyncMock(return_value=[
            TeamInfo(data={
                'id': 'lonely-team',
                'lead_id': 'lead-lonely',
                'name': 'Lonely Team',
                'parents': [],
                'description': 'Lonely team'
            })
        ])
        info_aggregator = create_mock_info_aggregator({'Python': ['lonely-team']})

        engine = NewsletterDisseminationEngine(team_processor, info_aggregator=info_aggregator, emails_dir=emails_dir)

        async def mock_process_team(team, all_info):
            assert all_info == []  # Verify empty list is passed
            return []  # No relevant information

        with patch.object(engine._newsletter_agent, 'process_team', side_effect=mock_process_team):
            results = await engine.disseminate(empty_info)

        assert len(results) == 0

        # Verify no email was created
        if emails_dir.exists():
            files = list(emails_dir.glob("lonely-team_*.txt"))
            assert len(files) == 0


class TestAgentToolIntegration:
    """Test the integration between agent and _write_email tool"""

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_send_out_email_called_from_process_team(self, emails_dir):
        """Test that _send_out_email works when invoked during process_team flow"""
        agent = NewsletterAgent(emails_dir=emails_dir)

        team = TeamInfo(data={
            'id': 'tool-test-team',
            'lead_id': 'lead-tool',
            'name': 'Tool Test Team',
            'parents': [],
            'description': 'Tool test team'
        })

        # Directly test the _send_out_email method
        await agent._send_out_email(
            subject="Tool Test",
            content="Testing the email tool",
            team_id="tool-test-team"
        )

        files = list(emails_dir.glob("tool-test-team_*.txt"))
        assert len(files) == 1

        with open(files[0], 'r') as f:
            content = f.read()
        assert "Subject: Tool Test" in content
        assert "Testing the email tool" in content

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_multiple_newsletters_for_same_team(self, emails_dir):
        """Test that a team can receive multiple newsletters"""
        import asyncio
        agent = NewsletterAgent(emails_dir=emails_dir)
        team_id = "multi-newsletter-team"

        # Send multiple emails with delay to ensure unique timestamps
        for i in range(3):
            await agent._send_out_email(
                subject=f"Newsletter {i+1}",
                content=f"Content for newsletter {i+1}",
                team_id=team_id
            )
            await asyncio.sleep(1.1)  # Wait to ensure different timestamps

        files = list(emails_dir.glob(f"{team_id}_*.txt"))

        # Should have 3 separate files
        assert len(files) >= 3
