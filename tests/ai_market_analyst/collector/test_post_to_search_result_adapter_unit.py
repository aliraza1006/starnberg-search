from datetime import datetime, timezone

from ai_market_analyst.collector.implementation.linkedin.post_source import LinkedInPost
from ai_market_analyst.collector.implementation.linkedin.post_to_search_result_adapter import (
    convert_posts_to_search_results,
)


def test_convert_empty_list_returns_empty():
    results = convert_posts_to_search_results([])
    assert results == []


def test_convert_single_post_with_all_fields():
    post = LinkedInPost(
        url="https://linkedin.com/post/123",
        text="This is a short post about our new product launch.",
        author_name="Acme Inc",
        author_url="https://linkedin.com/company/acme",
        published_at=datetime(2026, 1, 20, 10, 30, 0, tzinfo=timezone.utc),
        likes=100,
        comments=25,
    )

    results = convert_posts_to_search_results([post])

    assert len(results) == 1
    result = results[0]
    assert result.url == "https://linkedin.com/post/123"
    assert result.content == "This is a short post about our new product launch."
    assert result.published_date == "2026-01-20"
    assert result.title == "Acme Inc: This is a short post about our new product launch."
    assert result.score == 0.0


def test_convert_post_truncates_long_text_in_title():
    long_text = "A" * 100
    post = LinkedInPost(
        url="https://linkedin.com/post/456",
        text=long_text,
        author_name="BigCorp",
    )

    results = convert_posts_to_search_results([post])

    result = results[0]
    assert result.title == f"BigCorp: {'A' * 80}..."
    assert result.content == long_text


def test_convert_post_without_author_uses_default_prefix():
    post = LinkedInPost(
        url="https://linkedin.com/post/789",
        text="Some content here",
        author_name=None,
    )

    results = convert_posts_to_search_results([post])

    result = results[0]
    assert result.title.startswith("LinkedIn Post:")


def test_convert_post_without_published_date():
    post = LinkedInPost(
        url="https://linkedin.com/post/abc",
        text="No date post",
        published_at=None,
    )

    results = convert_posts_to_search_results([post])

    result = results[0]
    assert result.published_date is None


def test_convert_multiple_posts():
    posts = [
        LinkedInPost(url="https://linkedin.com/post/1", text="First"),
        LinkedInPost(url="https://linkedin.com/post/2", text="Second"),
        LinkedInPost(url="https://linkedin.com/post/3", text="Third"),
    ]

    results = convert_posts_to_search_results(posts)

    assert len(results) == 3
    assert [r.url for r in results] == [
        "https://linkedin.com/post/1",
        "https://linkedin.com/post/2",
        "https://linkedin.com/post/3",
    ]
