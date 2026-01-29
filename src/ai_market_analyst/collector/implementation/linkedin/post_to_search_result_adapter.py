from typing import List

from ai_market_analyst.collector.domain.search_client import SearchResult
from ai_market_analyst.collector.implementation.linkedin.post_source import LinkedInPost


def convert_posts_to_search_results(posts: List[LinkedInPost]) -> List[SearchResult]:
    return [_convert_post(post) for post in posts]


def _convert_post(post: LinkedInPost) -> SearchResult:
    title = _build_title(post)
    published_date = None
    if post.published_at is not None:
        published_date = post.published_at.strftime("%Y-%m-%d")

    return SearchResult(
        title=title,
        url=post.url,
        content=post.text,
        published_date=published_date,
        score=0.0,
    )


def _build_title(post: LinkedInPost) -> str:
    prefix = post.author_name or "LinkedIn Post"
    snippet = (post.text or "")[:80].replace("\n", " ").strip()
    if len(post.text or "") > 80:
        snippet += "..."
    return f"{prefix}: {snippet}" if snippet else prefix
