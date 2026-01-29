import pytest

from ai_market_analyst.collector.domain.search_client import SearchResult
from ai_market_analyst.collector.implementation.linkedin.company_url_resolver import LinkedInCompanyUrlResolver


class FakeSearchClient:
    def __init__(self, responses_by_query):
        self._responses_by_query = responses_by_query
        self.queries = []

    async def search(self, query: str, max_results: int = 10):
        self.queries.append((query, max_results))
        return self._responses_by_query.get(query, [])


@pytest.mark.asyncio
async def test_resolve_returns_company_url_when_present():
    responses = {
        'site:linkedin.com/company "WorkBoard"': [
            SearchResult(title="", url="https://www.linkedin.com/in/someone/", content=""),
            SearchResult(title="", url="https://www.linkedin.com/company/workboard/", content=""),
        ]
    }
    resolver = LinkedInCompanyUrlResolver(search_client=FakeSearchClient(responses))

    url = await resolver.resolve("WorkBoard")

    assert url == "https://www.linkedin.com/company/workboard/"


@pytest.mark.asyncio
async def test_resolve_ignores_non_company_urls():
    responses = {
        'site:linkedin.com/company "Acme"': [
            SearchResult(title="", url="https://www.linkedin.com/in/someone/", content=""),
            SearchResult(title="", url="https://www.linkedin.com/jobs/view/123", content=""),
            SearchResult(title="", url="https://example.com", content=""),
        ],
        "Acme linkedin company": [
            SearchResult(title="", url="https://www.linkedin.com/company/acme-inc/?trk=abc", content=""),
        ],
    }
    resolver = LinkedInCompanyUrlResolver(search_client=FakeSearchClient(responses))

    url = await resolver.resolve("Acme")

    assert url == "https://www.linkedin.com/company/acme-inc/"


@pytest.mark.asyncio
async def test_resolve_returns_none_when_not_found():
    responses = {
        'site:linkedin.com/company "Missing"': [
            SearchResult(title="", url="https://www.linkedin.com/in/someone/", content=""),
        ],
        "Missing linkedin company": [
            SearchResult(title="", url="https://example.com", content=""),
        ],
    }
    resolver = LinkedInCompanyUrlResolver(search_client=FakeSearchClient(responses))

    url = await resolver.resolve("Missing")

    assert url is None


@pytest.mark.asyncio
async def test_resolve_returns_none_on_empty_input():
    resolver = LinkedInCompanyUrlResolver(search_client=FakeSearchClient({}))

    url = await resolver.resolve("   ")

    assert url is None
