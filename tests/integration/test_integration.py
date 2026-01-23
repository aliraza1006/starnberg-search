"""
Integration test: Collector + Knowledge Base working together.

This test demonstrates the full flow:
1. Collector gathers competitor intelligence from the web
2. Knowledge Base stores it with deduplication
3. Knowledge Base provides pending items for dissemination

Usage:
    python -m ai_market_analyst.test_integration
"""

import asyncio
import os
import tempfile
from dotenv import load_dotenv

from ai_market_analyst.domain.data.topic import Topic
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.company_info import CompanyInfo

from ai_market_analyst.collector import (
    TavilySearchClient,
    SourceFilter,
    QueryGenerator,
    RelevanceEvaluator,
    CollectorImpl,
    AgnoAgent,
)

from ai_market_analyst.knowledge_base import (
    KnowledgeBaseImpl,
    FileStorageBackend,
    Deduplicator,
)


async def run_integration_test():
    """Run the full Collector → Knowledge Base integration."""
    
    print("=" * 60)
    print("Integration Test: Collector + Knowledge Base")
    print("=" * 60)

    # Check required env vars
    missing_vars = []
    for var in ["TAVILY_API_KEY", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_ENDPOINT"]:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"ERROR: Missing environment variables: {', '.join(missing_vars)}")
        return False

    # Use a temp file for the knowledge base
    with tempfile.TemporaryDirectory() as tmpdir:
        kb_file = os.path.join(tmpdir, "knowledge_base.json")

        # === Setup Collector ===
        print("\n[1/4] Setting up Collector...")
        agent = AgnoAgent()
        collector = CollectorImpl(
            search_client=TavilySearchClient(),
            query_generator=QueryGenerator(agent=agent, queries_per_topic=2),
            source_filter=SourceFilter(),
            relevance_evaluator=RelevanceEvaluator(agent=agent),
            max_results_per_query=3,
        )

        # === Setup Knowledge Base ===
        print("[2/4] Setting up Knowledge Base...")
        kb = KnowledgeBaseImpl(
            storage_backend=FileStorageBackend(file_path=kb_file),
            deduplicator=Deduplicator(),
        )

        # === Run Collector ===
        print("[3/4] Running Collector (searching for competitor news)...")
        team_info = TeamInfoAggregate(
            topics=[Topic(name="OpenAI and Anthropic competitor news")],
            teams_by_topic={"OpenAI and Anthropic competitor news": ["team-1"]},
        )
        company_info = CompanyInfo(
            strategy="We are an AI company competing with OpenAI and Anthropic in the LLM space"
        )

        collected = await collector.collect(
            team_info_aggregate=team_info,
            company_info=company_info,
        )
        print(f"    → Collector found {len(collected.information)} relevant items")

        # === Store in Knowledge Base ===
        print("[4/4] Storing in Knowledge Base...")
        await kb.add_information(collected)
        pending_count = await kb.get_pending_count()
        print(f"    → Knowledge Base has {pending_count} pending items")

        # === Simulate duplicate collection (run collector again) ===
        print("\n--- Simulating second collection run (testing deduplication) ---")
        await kb.add_information(collected)
        pending_after_dup = await kb.get_pending_count()
        print(f"    → After adding same items: {pending_after_dup} pending (should be same)")

        # === Retrieve for dissemination ===
        print("\n--- Retrieving items for dissemination ---")
        info_to_send = await kb.get_info_to_be_sent_out()
        print(f"    → Retrieved {len(info_to_send.information)} items to disseminate")

        # === Show the results ===
        print("\n" + "=" * 60)
        print("COLLECTED INTELLIGENCE:")
        print("=" * 60)
        for i, item in enumerate(info_to_send.information[:5], 1):
            print(f"\n[{i}] {item.tagline}")
            print(f"    Source: {item.source}")
            print(f"    Reason: {item.relevance_logic.reason}")
            print(f"    Topics: {', '.join(item.relevance_logic.relevent_topics)}")

        # === Verify state ===
        print("\n" + "=" * 60)
        print("VERIFICATION:")
        print("=" * 60)
        pending_after_send = await kb.get_pending_count()
        print(f"  Pending items after dissemination: {pending_after_send} (should be 0)")

        second_retrieval = await kb.get_info_to_be_sent_out()
        print(f"  Second retrieval count: {len(second_retrieval.information)} (should be 0)")

        all_items = await kb.get_all_items()
        print(f"  Total items in Knowledge Base: {len(all_items)}")

        success = (
            len(collected.information) > 0
            and pending_count == pending_after_dup  # Deduplication worked
            and pending_after_send == 0  # Items marked as disseminated
            and len(second_retrieval.information) == 0  # No double-sending
        )

        print("\n" + "=" * 60)
        if success:
            print("✓ INTEGRATION TEST PASSED")
        else:
            print("✗ INTEGRATION TEST FAILED")
        print("=" * 60)

        return success


async def main():
    load_dotenv()
    await run_integration_test()


if __name__ == "__main__":
    asyncio.run(main())
