"""
Tests for the _send_out_email functionality in NewsletterAgent.

Tests cover email file creation, content formatting, and edge cases.
"""

import pytest
import tempfile
from pathlib import Path
from ai_market_analyst.dissemination_engine.newsletter_writer import NewsletterAgent


@pytest.fixture
def emails_dir(tmp_path):
    """Provide a temporary emails directory for tests"""
    return tmp_path / "emails"


class TestSendOutEmail:
    """Test the _send_out_email method"""

    @pytest.mark.asyncio
    async def test_send_out_email_creates_directory(self, emails_dir):
        """Test that _send_out_email creates emails directory if it doesn't exist"""
        assert not emails_dir.exists()

        agent = NewsletterAgent(emails_dir=emails_dir)
        await agent._send_out_email(
            subject="Test Subject",
            content="Test Content",
            team_id="test-team"
        )

        assert emails_dir.exists()

    @pytest.mark.asyncio
    async def test_send_out_email_formats_content_correctly(self, emails_dir):
        """Test that email content is formatted correctly"""
        subject = "Weekly Newsletter"
        content = "This is the newsletter content"
        team_id = "backend-team"

        agent = NewsletterAgent(emails_dir=emails_dir)
        await agent._send_out_email(subject, content, team_id)

        # Find the created file
        files = list(emails_dir.glob(f"{team_id}_*.txt"))
        assert len(files) == 1

        # Read and verify content
        with open(files[0], 'r') as f:
            file_content = f.read()

        assert f"Subject: {subject}" in file_content
        assert content in file_content
        assert file_content.startswith("Subject:")

    @pytest.mark.asyncio
    async def test_send_out_email_generates_unique_filenames(self, emails_dir):
        """Test that multiple emails generate unique filenames"""
        import time
        team_id = "test-team"

        agent = NewsletterAgent(emails_dir=emails_dir)
        await agent._send_out_email("Subject 1", "Content 1", team_id)
        time.sleep(1.1)  # Wait to ensure different timestamps
        await agent._send_out_email("Subject 2", "Content 2", team_id)

        files = list(emails_dir.glob(f"{team_id}_*.txt"))

        # Should have 2 different files
        assert len(files) >= 2
        if len(files) == 2:
            assert files[0].name != files[1].name

    @pytest.mark.asyncio
    async def test_send_out_email_handles_empty_subject(self, emails_dir):
        """Test that _send_out_email handles empty subject line"""
        agent = NewsletterAgent(emails_dir=emails_dir)
        await agent._send_out_email(
            subject="",
            content="Some content here",
            team_id="empty-subject-team"
        )

        files = list(emails_dir.glob("empty-subject-team_*.txt"))
        assert len(files) == 1

        with open(files[0], 'r') as f:
            content = f.read()
        assert "Subject: " in content  # Subject line exists even if empty

    @pytest.mark.asyncio
    async def test_send_out_email_handles_empty_content(self, emails_dir):
        """Test that _send_out_email handles empty content body"""
        agent = NewsletterAgent(emails_dir=emails_dir)
        await agent._send_out_email(
            subject="Newsletter Update",
            content="",
            team_id="empty-content-team"
        )

        files = list(emails_dir.glob("empty-content-team_*.txt"))
        assert len(files) == 1

    @pytest.mark.asyncio
    async def test_send_out_email_handles_special_characters(self, emails_dir):
        """Test that _send_out_email handles special characters in content"""
        special_content = """
        ## Headlines
        - Item 1: <script>alert('test')</script>
        - Item 2: $$$Money$$$ & More
        - Item 3: "Quotes" and 'apostrophes'
        - Unicode: 日本語 中文 한국어
        """

        agent = NewsletterAgent(emails_dir=emails_dir)
        await agent._send_out_email(
            subject="Special Characters Test",
            content=special_content,
            team_id="special-chars"
        )

        files = list(emails_dir.glob("special-chars_*.txt"))
        assert len(files) == 1

        with open(files[0], 'r', encoding='utf-8') as f:
            saved_content = f.read()
        assert "日本語" in saved_content

    @pytest.mark.asyncio
    async def test_send_out_email_handles_very_long_content(self, emails_dir):
        """Test that _send_out_email handles very long content"""
        long_content = "A" * 100000  # 100KB of content

        agent = NewsletterAgent(emails_dir=emails_dir)
        await agent._send_out_email(
            subject="Long Content Test",
            content=long_content,
            team_id="long-content-team"
        )

        files = list(emails_dir.glob("long-content-team_*.txt"))
        assert len(files) == 1

        with open(files[0], 'r') as f:
            saved_content = f.read()
        assert len(saved_content) > 100000

    @pytest.mark.asyncio
    async def test_send_out_email_handles_multiline_subject(self, emails_dir):
        """Test that _send_out_email handles newlines in subject (edge case)"""
        agent = NewsletterAgent(emails_dir=emails_dir)
        await agent._send_out_email(
            subject="Subject Line\nWith Newline",
            content="Normal content",
            team_id="multiline-subject"
        )

        files = list(emails_dir.glob("multiline-subject_*.txt"))
        assert len(files) == 1
