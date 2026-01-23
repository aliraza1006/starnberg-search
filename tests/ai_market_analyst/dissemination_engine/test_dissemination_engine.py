"""
Test suite for the dissemination engine with reasoning agent.

Tests cover:
1. _write_email tool function
2. NewsletterAgent processing
3. DisseminationEngine orchestration
"""

import pytest
import asyncio
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut
from ai_market_analyst.domain.data.collected_information import RelevantInfo, RelevanceLogic
from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.domain.data.team_newsletter import TeamNewsletter
from ai_market_analyst.dissemination_engine.newsletter_writer import NewsletterAgent
from ai_market_analyst.dissemination_engine.dissemination_engine import NewsletterDisseminationEngine

# Helper to call the private method without initializing Agent
def _write_email(*args, **kwargs):
    agent = NewsletterAgent.__new__(NewsletterAgent)
    return NewsletterAgent._write_email(agent, *args, **kwargs)


class TestWriteEmailTool:
    """Test the _write_email tool function"""

    def setup_method(self):
        """Clean up emails directory before each test"""
        emails_dir = Path("emails")
        if emails_dir.exists():
            for file in emails_dir.glob("*.txt"):
                file.unlink()

    def teardown_method(self):
        """Clean up emails directory after each test"""
        emails_dir = Path("emails")
        if emails_dir.exists():
            for file in emails_dir.glob("*.txt"):
                file.unlink()

    def test_write_email_creates_directory(self, tmp_path):
        """Test that _write_email creates emails directory if it doesn't exist"""
        emails_dir = Path("emails")
        if emails_dir.exists():
            for file in emails_dir.glob("*.txt"):
                file.unlink()
            emails_dir.rmdir()
        
        assert not emails_dir.exists()
        
        result = _write_email(
            subject="Test Subject",
            content="Test Content",
            team_id="test-team"
        )
        
        assert emails_dir.exists()
    
    def test_write_email_formats_content_correctly(self):
        """Test that email content is formatted correctly"""
        subject = "Weekly Newsletter"
        content = "This is the newsletter content"
        team_id = "backend-team"
        
        result = _write_email(subject, content, team_id)
        
        # Find the created file
        emails_dir = Path("emails")
        files = list(emails_dir.glob(f"{team_id}_*.txt"))
        assert len(files) == 1
        
        # Read and verify content
        with open(files[0], 'r') as f:
            file_content = f.read()
        
        assert f"Subject: {subject}" in file_content
        assert content in file_content
        assert file_content.startswith("Subject:")
    
    def test_write_email_generates_unique_filenames(self):
        """Test that multiple emails generate unique filenames"""
        import time
        team_id = "test-team"
        
        result1 = _write_email("Subject 1", "Content 1", team_id)
        time.sleep(1.1)  # Wait to ensure different timestamps
        result2 = _write_email("Subject 2", "Content 2", team_id)
        
        emails_dir = Path("emails")
        files = list(emails_dir.glob(f"{team_id}_*.txt"))
        
        # Should have 2 different files
        assert len(files) >= 2
        if len(files) == 2:
            assert files[0].name != files[1].name
    
    def test_write_email_returns_success_message(self):
        """Test that _write_email returns a success message"""
        result = _write_email(
            subject="Test",
            content="Content",
            team_id="test-team"
        )

        assert "Email saved successfully" in result
        assert "test-team" in result
        assert ".txt" in result

    def test_write_email_handles_empty_subject(self):
        """Test that _write_email handles empty subject line"""
        result = _write_email(
            subject="",
            content="Some content here",
            team_id="empty-subject-team"
        )

        assert "Email saved successfully" in result

        emails_dir = Path("emails")
        files = list(emails_dir.glob("empty-subject-team_*.txt"))
        assert len(files) == 1

        with open(files[0], 'r') as f:
            content = f.read()
        assert "Subject: " in content  # Subject line exists even if empty

    def test_write_email_handles_empty_content(self):
        """Test that _write_email handles empty content body"""
        result = _write_email(
            subject="Newsletter Update",
            content="",
            team_id="empty-content-team"
        )

        assert "Email saved successfully" in result

        emails_dir = Path("emails")
        files = list(emails_dir.glob("empty-content-team_*.txt"))
        assert len(files) == 1

    def test_write_email_handles_special_characters_in_content(self):
        """Test that _write_email handles special characters in content"""
        special_content = """
        ## Headlines
        - Item 1: <script>alert('test')</script>
        - Item 2: $$$Money$$$ & More
        - Item 3: "Quotes" and 'apostrophes'
        - Unicode: 日本語 中文 한국어 🎉
        """

        result = _write_email(
            subject="Special Characters Test",
            content=special_content,
            team_id="special-chars"
        )

        assert "Email saved successfully" in result

        emails_dir = Path("emails")
        files = list(emails_dir.glob("special-chars_*.txt"))
        assert len(files) == 1

        with open(files[0], 'r', encoding='utf-8') as f:
            saved_content = f.read()
        assert "日本語" in saved_content
        assert "🎉" in saved_content

    def test_write_email_handles_very_long_content(self):
        """Test that _write_email handles very long content"""
        long_content = "A" * 100000  # 100KB of content

        result = _write_email(
            subject="Long Content Test",
            content=long_content,
            team_id="long-content-team"
        )

        assert "Email saved successfully" in result

        emails_dir = Path("emails")
        files = list(emails_dir.glob("long-content-team_*.txt"))
        assert len(files) == 1

        with open(files[0], 'r') as f:
            saved_content = f.read()
        assert len(saved_content) > 100000

    def test_write_email_handles_multiline_subject(self):
        """Test that _write_email handles newlines in subject (edge case)"""
        result = _write_email(
            subject="Subject Line\nWith Newline",
            content="Normal content",
            team_id="multiline-subject"
        )

        assert "Email saved successfully" in result

        emails_dir = Path("emails")
        files = list(emails_dir.glob("multiline-subject_*.txt"))
        assert len(files) == 1


class TestNewsletterAgent:
    """Test the NewsletterAgent class"""
    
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
                    relevent_topics=["Python", "Performance"]
                )
            ),
            RelevantInfo(
                tagline="New PostgreSQL Features",
                source="https://postgresql.org",
                relevance_logic=RelevanceLogic(
                    reason="Database improvements",
                    relevent_topics=["Databases", "PostgreSQL"]
                )
            ),
            RelevantInfo(
                tagline="React 19 Released",
                source="https://react.dev",
                relevance_logic=RelevanceLogic(
                    reason="Frontend framework update",
                    relevent_topics=["React", "Frontend"]
                )
            )
        ]
    
    def test_agent_initialization(self):
        """Test that NewsletterAgent initializes correctly"""
        agent = NewsletterAgent()
        
        assert agent.agent is not None
        assert hasattr(agent, 'process_team')
        assert hasattr(agent, '_prepare_prompt')
    
    def test_prepare_prompt_includes_team_info(self, sample_team, sample_info):
        """Test that prompt includes all team information"""
        agent = NewsletterAgent()
        prompt = agent._prepare_prompt(sample_team, sample_info)
        
        # Check team info is included
        assert 'backend-team' in prompt
        assert 'Python' in prompt
        assert 'Databases' in prompt
        assert 'API Design' in prompt
        assert 'Performance' in prompt
        assert 'Security' in prompt
    
    def test_prepare_prompt_includes_all_information(self, sample_team, sample_info):
        """Test that prompt includes ALL information items"""
        agent = NewsletterAgent()
        prompt = agent._prepare_prompt(sample_team, sample_info)
        
        # Check all info items are included
        assert 'Python 3.14 Released' in prompt
        assert 'New PostgreSQL Features' in prompt
        assert 'React 19 Released' in prompt
        
        # Check sources
        assert 'https://python.org/news' in prompt
        assert 'https://postgresql.org' in prompt
        assert 'https://react.dev' in prompt
    
    def test_prepare_prompt_includes_task_instructions(self, sample_team, sample_info):
        """Test that prompt includes clear task instructions"""
        agent = NewsletterAgent()
        prompt = agent._prepare_prompt(sample_team, sample_info)
        
        assert '_write_email' in prompt
        assert 'Analyze' in prompt or 'analyze' in prompt
        assert 'relevant' in prompt
    
    @patch('ai_market_analyst.dissemination_engine.newsletter_writer.Agent')
    def test_process_team_calls_agent_run(self, mock_agent_class, sample_team, sample_info):
        """Test that process_team calls the agent's run method"""
        # Setup mock
        mock_agent_instance = Mock()
        mock_agent_instance.run.return_value = Mock(content="Email sent successfully")
        mock_agent_class.return_value = mock_agent_instance

        agent = NewsletterAgent()
        result = agent.process_team(sample_team, sample_info)

        # Verify agent.run was called
        mock_agent_instance.run.assert_called_once()
        assert result == "Email sent successfully"

    def test_prepare_prompt_with_empty_info_list(self, sample_team):
        """Test that prompt handles empty information list gracefully"""
        agent = NewsletterAgent()
        prompt = agent._prepare_prompt(sample_team, [])

        # Should still include team context
        assert 'backend-team' in prompt
        assert 'Python' in prompt

        # Should have the task instructions even with no info
        assert '_write_email' in prompt
        assert 'Available Information' in prompt

    def test_prepare_prompt_with_missing_team_keys(self):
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
                    relevent_topics=["Testing"]
                )
            )
        ]

        prompt = agent._prepare_prompt(incomplete_team, info)

        # Should handle missing keys with defaults
        assert 'incomplete-team' in prompt
        assert 'Not specified' in prompt  # Default when topics/interests missing

    def test_prepare_prompt_with_empty_team_data(self):
        """Test that prompt handles empty team data dict"""
        empty_team = TeamInfo(data={})

        agent = NewsletterAgent()
        info = [
            RelevantInfo(
                tagline="Test Info",
                source="https://test.com",
                relevance_logic=RelevanceLogic(
                    reason="Test reason",
                    relevent_topics=["Testing"]
                )
            )
        ]

        prompt = agent._prepare_prompt(empty_team, info)

        # Should use 'unknown' as default team_id
        assert 'unknown' in prompt
        assert '_write_email' in prompt

    def test_prepare_prompt_with_single_info_item(self, sample_team):
        """Test prompt generation with exactly one info item"""
        agent = NewsletterAgent()
        single_info = [
            RelevantInfo(
                tagline="Single Item",
                source="https://single.com",
                relevance_logic=RelevanceLogic(
                    reason="Only reason",
                    relevent_topics=["Python"]
                )
            )
        ]

        prompt = agent._prepare_prompt(sample_team, single_info)

        assert 'Single Item' in prompt
        assert 'Item 1' in prompt
        # Should NOT have Item 2
        assert 'Item 2' not in prompt

    def test_prepare_prompt_with_many_info_items(self, sample_team):
        """Test prompt generation with many info items"""
        agent = NewsletterAgent()
        many_info = [
            RelevantInfo(
                tagline=f"Info Item {i}",
                source=f"https://source{i}.com",
                relevance_logic=RelevanceLogic(
                    reason=f"Reason {i}",
                    relevent_topics=[f"Topic{i}"]
                )
            )
            for i in range(20)
        ]

        prompt = agent._prepare_prompt(sample_team, many_info)

        # Should include all 20 items
        assert 'Item 20' in prompt
        assert 'Info Item 19' in prompt
        assert 'https://source0.com' in prompt

    @patch('ai_market_analyst.dissemination_engine.newsletter_writer.Agent')
    def test_process_team_with_empty_agent_response(self, mock_agent_class, sample_team, sample_info):
        """Test handling of empty agent response"""
        mock_agent_instance = Mock()
        mock_agent_instance.run.return_value = Mock(content="")
        mock_agent_class.return_value = mock_agent_instance

        agent = NewsletterAgent()
        result = agent.process_team(sample_team, sample_info)

        assert result == ""

    @patch('ai_market_analyst.dissemination_engine.newsletter_writer.Agent')
    def test_process_team_with_none_content(self, mock_agent_class, sample_team, sample_info):
        """Test handling when agent returns None content"""
        mock_agent_instance = Mock()
        mock_agent_instance.run.return_value = Mock(content=None)
        mock_agent_class.return_value = mock_agent_instance

        agent = NewsletterAgent()
        result = agent.process_team(sample_team, sample_info)

        assert result is None


class TestDisseminationEngine:
    """Test the NewsletterDisseminationEngine orchestrator"""
    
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
                        relevent_topics=["Python"]
                    )
                ),
                RelevantInfo(
                    tagline="PostgreSQL 17 Released",
                    source="https://postgresql.org",
                    relevance_logic=RelevanceLogic(
                        reason="Database update",
                        relevent_topics=["Databases"]
                    )
                )
            ]
        )
    
    @pytest.fixture
    def mock_team_processor(self):
        """Create a mock team processor"""
        processor = Mock()
        processor.get_info_about_all_teams.return_value = [
            TeamInfo(data={
                'team_id': 'backend-team',
                'topics': ['Python', 'Databases'],
                'interests': ['Performance']
            }),
            TeamInfo(data={
                'team_id': 'frontend-team',
                'topics': ['React', 'TypeScript'],
                'interests': ['UI/UX']
            })
        ]
        return processor
    
    def test_engine_initialization(self, mock_team_processor):
        """Test that NewsletterDisseminationEngine initializes correctly"""
        engine = NewsletterDisseminationEngine(mock_team_processor)
        
        assert engine.team_processor == mock_team_processor
        assert isinstance(engine.newsletter_agent, NewsletterAgent)
    
    @pytest.mark.asyncio
    async def test_orchestrator_processes_all_teams(self, sample_info_to_send, mock_team_processor):
        """Test that orchestrator processes all teams"""
        engine = NewsletterDisseminationEngine(mock_team_processor)
        
        # Mock the agent's process_team method
        with patch.object(engine.newsletter_agent, 'process_team') as mock_process:
            mock_process.return_value = "Email sent"
            
            results = await engine.disseminate(sample_info_to_send)
            
            # Should process 2 teams
            assert len(results) == 2
            assert mock_process.call_count == 2
    
    @pytest.mark.asyncio
    async def test_orchestrator_passes_all_info_to_agent(self, sample_info_to_send, mock_team_processor):
        """Test that ALL information is passed to the agent for each team"""
        engine = NewsletterDisseminationEngine(mock_team_processor)
        
        with patch.object(engine.newsletter_agent, 'process_team') as mock_process:
            mock_process.return_value = "Email sent"
            
            await engine.disseminate(sample_info_to_send)
            
            # Check that both calls received the same full list of info
            call_args_list = mock_process.call_args_list
            for call_args in call_args_list:
                _, kwargs = call_args
                all_info = call_args[0][1]  # Second argument is all_info
                assert len(all_info) == 2  # All info items passed
    
    @pytest.mark.asyncio
    async def test_orchestrator_returns_success_results(self, sample_info_to_send, mock_team_processor):
        """Test that orchestrator returns success results for each team"""
        engine = NewsletterDisseminationEngine(mock_team_processor)
        
        with patch.object(engine.newsletter_agent, 'process_team') as mock_process:
            mock_process.return_value = "Email saved to emails/backend-team_123.txt"
            
            results = await engine.disseminate(sample_info_to_send)
            
            # Check result structure - now returns TeamNewsletter objects
            for result in results:
                assert isinstance(result, TeamNewsletter)
                assert result.team_id is not None
                assert result.final_content is not None
    
    @pytest.mark.asyncio
    async def test_orchestrator_handles_errors_gracefully(self, sample_info_to_send, mock_team_processor):
        """Test that orchestrator handles errors without stopping"""
        engine = NewsletterDisseminationEngine(mock_team_processor)

        with patch.object(engine.newsletter_agent, 'process_team') as mock_process:
            # First team succeeds, second fails
            mock_process.side_effect = [
                "Email sent successfully",
                Exception("Agent error")
            ]

            results = await engine.disseminate(sample_info_to_send)

            # Should have results for both teams
            assert len(results) == 2

            # First should succeed
            assert isinstance(results[0], TeamNewsletter)
            assert results[0].final_content == "Email sent successfully"

            # Second should have error content and empty relevant_info
            assert isinstance(results[1], TeamNewsletter)
            assert results[1].relevant_info == []
            assert "Error processing team frontend-team" in results[1].final_content
            assert "Agent error" in results[1].final_content

    @pytest.mark.asyncio
    async def test_orchestrator_with_empty_teams_list(self, sample_info_to_send):
        """Test orchestrator when no teams are available"""
        empty_team_processor = Mock()
        empty_team_processor.get_info_about_all_teams.return_value = []

        engine = NewsletterDisseminationEngine(empty_team_processor)

        with patch.object(engine.newsletter_agent, 'process_team') as mock_process:
            results = await engine.disseminate(sample_info_to_send)

            # Should return empty list
            assert results == []
            # Agent should never be called
            mock_process.assert_not_called()

    @pytest.mark.asyncio
    async def test_orchestrator_with_empty_info_list(self, mock_team_processor):
        """Test orchestrator when no information is available"""
        empty_info = InfoToBeSentOut(information=[])

        engine = NewsletterDisseminationEngine(mock_team_processor)

        with patch.object(engine.newsletter_agent, 'process_team') as mock_process:
            mock_process.return_value = "No relevant information"

            results = await engine.disseminate(empty_info)

            # Should still process all teams
            assert len(results) == 2
            # Agent should be called with empty info list
            for call_args in mock_process.call_args_list:
                all_info = call_args[0][1]
                assert all_info == []

    @pytest.mark.asyncio
    async def test_orchestrator_all_teams_fail(self, sample_info_to_send, mock_team_processor):
        """Test orchestrator when all teams fail"""
        engine = NewsletterDisseminationEngine(mock_team_processor)

        with patch.object(engine.newsletter_agent, 'process_team') as mock_process:
            mock_process.side_effect = Exception("Agent crashed")

            results = await engine.disseminate(sample_info_to_send)

            # Should have error results for all teams
            assert len(results) == 2
            for result in results:
                assert isinstance(result, TeamNewsletter)
                assert result.relevant_info == []
                assert result.final_content.startswith("Error processing team")

    @pytest.mark.asyncio
    async def test_orchestrator_team_processor_raises_exception(self, sample_info_to_send):
        """Test orchestrator when team_processor.get_info_about_all_teams() raises exception"""
        failing_processor = Mock()
        failing_processor.get_info_about_all_teams.side_effect = Exception("Database connection failed")

        engine = NewsletterDisseminationEngine(failing_processor)

        # Should propagate the exception
        with pytest.raises(Exception) as exc_info:
            await engine.disseminate(sample_info_to_send)

        assert "Database connection failed" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_orchestrator_with_single_team(self, sample_info_to_send):
        """Test orchestrator with exactly one team"""
        single_team_processor = Mock()
        single_team_processor.get_info_about_all_teams.return_value = [
            TeamInfo(data={
                'team_id': 'solo-team',
                'topics': ['Solo'],
                'interests': ['Independence']
            })
        ]

        engine = NewsletterDisseminationEngine(single_team_processor)

        with patch.object(engine.newsletter_agent, 'process_team') as mock_process:
            mock_process.return_value = "Email sent"

            results = await engine.disseminate(sample_info_to_send)

            assert len(results) == 1
            assert results[0].team_id == 'solo-team'
            assert results[0].final_content == "Email sent"

    @pytest.mark.asyncio
    async def test_orchestrator_with_many_teams(self, sample_info_to_send):
        """Test orchestrator with many teams"""
        many_teams_processor = Mock()
        many_teams_processor.get_info_about_all_teams.return_value = [
            TeamInfo(data={
                'team_id': f'team-{i}',
                'topics': [f'Topic{i}'],
                'interests': [f'Interest{i}']
            })
            for i in range(50)
        ]

        engine = NewsletterDisseminationEngine(many_teams_processor)

        with patch.object(engine.newsletter_agent, 'process_team') as mock_process:
            mock_process.return_value = "Email sent"

            results = await engine.disseminate(sample_info_to_send)

            assert len(results) == 50
            assert mock_process.call_count == 50

    @pytest.mark.asyncio
    async def test_orchestrator_preserves_team_order(self, sample_info_to_send, mock_team_processor):
        """Test that orchestrator processes teams in order"""
        engine = NewsletterDisseminationEngine(mock_team_processor)

        with patch.object(engine.newsletter_agent, 'process_team') as mock_process:
            mock_process.return_value = "Email sent"

            results = await engine.disseminate(sample_info_to_send)

            # Check order matches
            assert results[0].team_id == 'backend-team'
            assert results[1].team_id == 'frontend-team'

    def test_engine_accepts_different_team_processor_types(self):
        """Test that engine works with various team processor implementations"""
        # Test with Mock
        mock_processor = Mock()
        mock_processor.get_info_about_all_teams.return_value = []
        engine1 = NewsletterDisseminationEngine(mock_processor)
        assert engine1.team_processor is mock_processor

        # Test with MagicMock
        magic_processor = MagicMock()
        magic_processor.get_info_about_all_teams.return_value = []
        engine2 = NewsletterDisseminationEngine(magic_processor)
        assert engine2.team_processor is magic_processor


class TestTeamProcessorCompatibility:
    """Test compatibility with team_info_processor interface"""
    
    @pytest.mark.asyncio
    async def test_dissemination_engine_with_interface_method_name(self):
        """Test that engine works with get_info_about_all_teams() method"""
        # Create mock that follows the actual TeamInfoProcessor interface
        mock_processor = Mock(spec=['get_info_about_all_teams'])
        mock_processor.get_info_about_all_teams.return_value = [
            TeamInfo(data={
                'team_id': 'interface-team',
                'topics': ['Python'],
                'interests': ['Testing']
            })
        ]
        
        info = InfoToBeSentOut(
            information=[
                RelevantInfo(
                    tagline="Test Info",
                    source="https://test.com",
                    relevance_logic=RelevanceLogic(
                        reason="Test",
                        relevent_topics=["Python"]
                    )
                )
            ]
        )
        
        engine = NewsletterDisseminationEngine(mock_processor)
        
        with patch.object(engine.newsletter_agent, 'process_team') as mock_process:
            mock_process.return_value = "Email sent"
            
            results = await engine.disseminate(info)
        
        # Verify it called the interface method
        mock_processor.get_info_about_all_teams.assert_called_once()
        assert len(results) == 1
        assert results[0].team_id == 'interface-team'
    
    @pytest.mark.asyncio
    async def test_dissemination_engine_requires_correct_interface_method(self):
        """Test that engine requires get_info_about_all_teams() method"""
        # Create mock without the required method
        mock_processor = Mock(spec=['some_other_method'])
        
        info = InfoToBeSentOut(
            information=[
                RelevantInfo(
                    tagline="Test Info",
                    source="https://test.com",
                    relevance_logic=RelevanceLogic(
                        reason="Test",
                        relevent_topics=["Python"]
                    )
                )
            ]
        )
        
        engine = NewsletterDisseminationEngine(mock_processor)
        
        # Should raise AttributeError when trying to call missing method
        with pytest.raises(AttributeError):
            await engine.disseminate(info)
    
    def test_team_info_structure_compatibility(self):
        """Test that TeamInfo structure matches what the engine expects"""
        # This is the structure from team-info-processor branch
        team = TeamInfo(data={
            'team_id': 'test-team',
            'topics': ['Python', 'API Design'],
            'interests': ['Performance', 'Security']
        })
        
        # Engine expects to access these fields
        assert team.data.get('team_id') == 'test-team'
        assert 'topics' in team.data
        assert 'interests' in team.data
        assert isinstance(team.data['topics'], list)
        assert isinstance(team.data['interests'], list)


class TestIntegration:
    """Integration tests for the full workflow"""
    
    def setup_method(self):
        """Clean up before each test"""
        emails_dir = Path("emails")
        if emails_dir.exists():
            for file in emails_dir.glob("*.txt"):
                file.unlink()
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_full_workflow_with_mocked_agent(self):
        """Test the complete workflow with mocked agent responses"""
        # Setup data
        info = InfoToBeSentOut(
            information=[
                RelevantInfo(
                    tagline="Test Info",
                    source="https://test.com",
                    relevance_logic=RelevanceLogic(
                        reason="Test reason",
                        relevent_topics=["Testing"]
                    )
                )
            ]
        )
        
        team_processor = Mock()
        team_processor.get_info_about_all_teams.return_value = [
            TeamInfo(data={
                'team_id': 'test-team',
                'topics': ['Testing'],
                'interests': ['Quality']
            })
        ]
        
        # Create engine
        engine = NewsletterDisseminationEngine(team_processor)
        
        # Mock the agent to actually call _write_email
        def mock_process_team(team, all_info):
            return _write_email(
                subject="Test Newsletter",
                content="This is a test email",
                team_id=team.data['team_id']
            )
        
        with patch.object(engine.newsletter_agent, 'process_team', side_effect=mock_process_team):
            results = await engine.disseminate(info)
        
        # Verify results
        assert len(results) == 1
        assert isinstance(results[0], TeamNewsletter)
        assert results[0].team_id == 'test-team'
        
        # Verify email was created
        emails_dir = Path("emails")
        files = list(emails_dir.glob("test-team_*.txt"))
        assert len(files) == 1
        
        # Verify content
        with open(files[0], 'r') as f:
            content = f.read()
        assert "Subject: Test Newsletter" in content
        assert "This is a test email" in content

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_full_workflow_with_multiple_teams(self):
        """Test complete workflow with multiple teams creating emails"""
        # Setup data
        info = InfoToBeSentOut(
            information=[
                RelevantInfo(
                    tagline="Python Update",
                    source="https://python.org",
                    relevance_logic=RelevanceLogic(
                        reason="Language update",
                        relevent_topics=["Python", "Backend"]
                    )
                ),
                RelevantInfo(
                    tagline="React News",
                    source="https://react.dev",
                    relevance_logic=RelevanceLogic(
                        reason="Frontend framework",
                        relevent_topics=["React", "Frontend"]
                    )
                )
            ]
        )

        team_processor = Mock()
        team_processor.get_info_about_all_teams.return_value = [
            TeamInfo(data={
                'team_id': 'alpha-team',
                'topics': ['Python'],
                'interests': ['Backend']
            }),
            TeamInfo(data={
                'team_id': 'beta-team',
                'topics': ['React'],
                'interests': ['Frontend']
            }),
            TeamInfo(data={
                'team_id': 'gamma-team',
                'topics': ['DevOps'],
                'interests': ['Infrastructure']
            })
        ]

        engine = NewsletterDisseminationEngine(team_processor)

        # Track calls and create emails only for relevant teams
        calls_made = []

        def mock_process_team(team, all_info):
            team_id = team.data['team_id']
            calls_made.append(team_id)
            if team_id in ['alpha-team', 'beta-team']:
                return _write_email(
                    subject=f"Newsletter for {team_id}",
                    content=f"Content tailored for {team_id}",
                    team_id=team_id
                )
            return "No relevant information for this team."

        with patch.object(engine.newsletter_agent, 'process_team', side_effect=mock_process_team):
            results = await engine.disseminate(info)

        # Verify all teams processed
        assert len(results) == 3
        assert calls_made == ['alpha-team', 'beta-team', 'gamma-team']

        # Verify emails created only for relevant teams
        emails_dir = Path("emails")
        for team_id in ['alpha-team', 'beta-team']:
            files = list(emails_dir.glob(f"{team_id}_*.txt"))
            assert len(files) == 1
        gamma_files = list(emails_dir.glob("gamma-team_*.txt"))
        assert len(gamma_files) == 0

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_workflow_with_partial_failures(self):
        """Test workflow where some teams succeed and some fail"""
        info = InfoToBeSentOut(
            information=[
                RelevantInfo(
                    tagline="Test Info",
                    source="https://test.com",
                    relevance_logic=RelevanceLogic(
                        reason="Test",
                        relevent_topics=["Testing"]
                    )
                )
            ]
        )

        team_processor = Mock()
        team_processor.get_info_about_all_teams.return_value = [
            TeamInfo(data={'team_id': 'success-team', 'topics': [], 'interests': []}),
            TeamInfo(data={'team_id': 'fail-team', 'topics': [], 'interests': []}),
            TeamInfo(data={'team_id': 'success2-team', 'topics': [], 'interests': []})
        ]

        engine = NewsletterDisseminationEngine(team_processor)

        def mock_process_team(team, all_info):
            team_id = team.data['team_id']
            if 'fail' in team_id:
                raise Exception(f"Processing failed for {team_id}")
            return _write_email(
                subject=f"Newsletter for {team_id}",
                content="Success content",
                team_id=team_id
            )

        with patch.object(engine.newsletter_agent, 'process_team', side_effect=mock_process_team):
            results = await engine.disseminate(info)

        # Check mixed results
        assert len(results) == 3
        assert results[0].final_content is not None  # success
        assert results[1].relevant_info == []  # error
        assert "Processing failed for fail-team" in results[1].final_content
        assert results[2].final_content is not None  # success

        # Only successful teams should have emails
        emails_dir = Path("emails")
        success_files = list(emails_dir.glob("success-team_*.txt"))
        success2_files = list(emails_dir.glob("success2-team_*.txt"))
        fail_files = list(emails_dir.glob("fail-team_*.txt"))

        assert len(success_files) == 1
        assert len(success2_files) == 1
        assert len(fail_files) == 0

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_workflow_with_empty_info(self):
        """Test workflow when there's no information to disseminate"""
        empty_info = InfoToBeSentOut(information=[])

        team_processor = Mock()
        team_processor.get_info_about_all_teams.return_value = [
            TeamInfo(data={
                'team_id': 'lonely-team',
                'topics': ['Python'],
                'interests': ['Learning']
            })
        ]

        engine = NewsletterDisseminationEngine(team_processor)

        def mock_process_team(team, all_info):
            assert all_info == []  # Verify empty list is passed
            return "No relevant information for this team."

        with patch.object(engine.newsletter_agent, 'process_team', side_effect=mock_process_team):
            results = await engine.disseminate(empty_info)

        assert len(results) == 1
        assert isinstance(results[0], TeamNewsletter)
        assert results[0].final_content is not None

        # Verify no email was created
        emails_dir = Path("emails")
        files = list(emails_dir.glob("lonely-team_*.txt"))
        assert len(files) == 0


class TestPromptFormatting:
    """Test specific prompt formatting behaviors"""

    @pytest.fixture
    def agent(self):
        return NewsletterAgent()

    def test_prompt_structure_has_required_sections(self, agent):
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
                    relevent_topics=["Python"]
                )
            )
        ]

        prompt = agent._prepare_prompt(team, info)

        # Check required sections exist
        assert '# Task:' in prompt
        assert '## Team Context' in prompt
        assert '## Available Information' in prompt
        assert '## Your Task' in prompt

    def test_prompt_info_items_are_numbered(self, agent):
        """Test that information items are properly numbered"""
        team = TeamInfo(data={'team_id': 'test', 'topics': [], 'interests': []})
        info = [
            RelevantInfo(
                tagline=f"Item {i}",
                source=f"https://item{i}.com",
                relevance_logic=RelevanceLogic(reason=f"Reason {i}", relevent_topics=[])
            )
            for i in range(5)
        ]

        prompt = agent._prepare_prompt(team, info)

        assert '### Item 1' in prompt
        assert '### Item 2' in prompt
        assert '### Item 3' in prompt
        assert '### Item 4' in prompt
        assert '### Item 5' in prompt

    def test_prompt_includes_team_id_in_tool_call_instruction(self, agent):
        """Test that the tool call instruction includes the correct team_id"""
        team = TeamInfo(data={
            'team_id': 'specific-team-xyz',
            'topics': [],
            'interests': []
        })

        prompt = agent._prepare_prompt(team, [])

        assert "team_id='specific-team-xyz'" in prompt


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
