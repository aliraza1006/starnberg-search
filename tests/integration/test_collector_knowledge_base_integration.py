"""
Integration test: Collector + Knowledge Base working together.

This test demonstrates the full flow:
1. Collector gathers competitor intelligence from the web
2. Knowledge Base stores it with deduplication
3. Knowledge Base provides pending items for dissemination

Run with: pytest tests/integration/test_collector_knowledge_base_integration.py -v -m agent
Skip with: pytest -m "not agent"
"""

import os
import tempfile

import pytest

from ai_market_analyst.collector import (
    CollectorImpl,
    QueryGenerator,
    RelevanceEvaluator,
    SourceFilter,
    TavilySearchClient,
)
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.domain.data.expert_input import ExpertInput
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.topic import Topic
from ai_market_analyst.knowledge_base import (
    Deduplicator,
    FileStorageBackend,
    KnowledgeBaseImpl,
)


def has_tavily_credentials():
    return bool(os.getenv("TAVILY_API_KEY"))


def has_azure_credentials():
    return (
        bool(os.getenv("AZURE_OPENAI_API_KEY")) and
        bool(os.getenv("AZURE_OPENAI_ENDPOINT")) and
        bool(os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"))
    )


@pytest.mark.asyncio
@pytest.mark.agent
@pytest.mark.tavily
@pytest.mark.integration
@pytest.mark.skipif(
    not has_tavily_credentials() or not has_azure_credentials(),
    reason="TAVILY_API_KEY and Azure OpenAI credentials required"
)
async def test_collector_knowledge_base_integration():
    """Run the full Collector → Knowledge Base integration."""

    # Use a temp file for the knowledge base
    with tempfile.TemporaryDirectory() as tmpdir:
        kb_file = os.path.join(tmpdir, "knowledge_base.json")

        # === Setup Collector ===
        deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o-mini")
        company_info = CompanyInfo(
            strategy="We are an AI company competing with OpenAI and Anthropic in the LLM space"
        )
        collector = CollectorImpl(
            search_client=TavilySearchClient(),
            query_generator=QueryGenerator(
                queries_per_topic=2,
                azure_openai_model_id=deployment_name
            ),
            source_filter=SourceFilter(),
            relevance_evaluator=RelevanceEvaluator(
                azure_openai_model_id=deployment_name
            ),
            max_results_per_query=3,
            company_info=company_info,
            expert_input=ExpertInput(
                guidelines=""
            )
        )

        # === Setup Knowledge Base ===
        kb = KnowledgeBaseImpl(
            storage_backend=FileStorageBackend(file_path=kb_file),
            deduplicator=Deduplicator(),
        )

        # === Run Collector ===
        team_info = TeamInfoAggregate(
            topics=[Topic(name="OpenAI and Anthropic competitor news")],
            teams_by_topic={"OpenAI and Anthropic competitor news": ["team-1"]},
        )

        collected = await collector.collect(
            team_info_aggregate=team_info,
        )
        
        # === Store in Knowledge Base ===
        await kb.add_information(collected)
        pending_count = await kb.get_pending_count()
        
        # === Simulate duplicate collection (run collector again) ===
        await kb.add_information(collected)
        pending_after_dup = await kb.get_pending_count()
        
        # === Retrieve for dissemination ===
        info_to_send = await kb.get_info_to_be_sent_out()
        
        # === Verify state ===
        pending_after_send = await kb.get_pending_count()
        second_retrieval = await kb.get_info_to_be_sent_out()
        all_items = await kb.get_all_items()
        
        # Assertions
        assert isinstance(collected.information, list)
        assert pending_count == pending_after_dup, "Deduplication should work"
        assert pending_after_send == 0, "Items should be marked as disseminated"
        assert len(second_retrieval.information) == 0, "No double-sending should occur"
