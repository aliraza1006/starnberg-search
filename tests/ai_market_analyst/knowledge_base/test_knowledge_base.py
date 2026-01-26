"""
Test script for the Knowledge Base module.

Usage:
    python -m ai_market_analyst.knowledge_base.test_knowledge_base
"""

import asyncio
import os
import tempfile

from ai_market_analyst.domain.data.collected_information import (
    CollectedInformation,
    RelevantInfo,
    RelevanceLogic,
)

from ai_market_analyst.knowledge_base import (
    KnowledgeBaseImpl,
    FileStorageBackend,
    Deduplicator,
    ItemStatus,
)


async def test_deduplicator():
    """Test deduplication logic."""
    print("\n=== Testing Deduplicator ===")

    deduplicator = Deduplicator()

    item1 = RelevantInfo(
        tagline="News about OpenAI",
        source="https://example.com/article1",
        relevance_logic=RelevanceLogic(reason="Competitor news", relevant_topics=["AI"]),
    )
    item2 = RelevantInfo(
        tagline="Different news",
        source="https://example.com/article2",
        relevance_logic=RelevanceLogic(reason="Market update", relevant_topics=["Market"]),
    )
    item3_duplicate = RelevantInfo(
        tagline="Same URL different tagline",
        source="https://example.com/article1",
        relevance_logic=RelevanceLogic(reason="Same source", relevant_topics=["AI"]),
    )

    key1 = deduplicator.get_duplicate_key(item1)
    key3 = deduplicator.get_duplicate_key(item3_duplicate)

    print(f"  Item 1 key: {key1}")
    print(f"  Item 3 key (same URL): {key3}")
    print(f"  Keys match: {key1 == key3}")

    return key1 == key3


async def test_storage_backend():
    """Test file storage backend."""
    print("\n=== Testing FileStorageBackend ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        file_path = os.path.join(tmpdir, "test_kb.json")
        backend = FileStorageBackend(file_path=file_path)

        items = await backend.load_all()
        print(f"  Initial load (empty): {len(items)} items")

        from datetime import datetime
        from ai_market_analyst.knowledge_base.storage_model import StoredItem

        test_item = StoredItem(
            id="test123",
            relevant_info=RelevantInfo(
                tagline="Test news",
                source="https://test.com/news",
                relevance_logic=RelevanceLogic(reason="Test", relevant_topics=["Test"]),
            ),
            status=ItemStatus.PENDING,
            created_at=datetime.now(),
        )

        await backend.save_all([test_item])
        print(f"  Saved 1 item to {file_path}")

        loaded = await backend.load_all()
        print(f"  Loaded back: {len(loaded)} items")
        print(f"  Item ID matches: {loaded[0].id == 'test123'}")

        return len(loaded) == 1 and loaded[0].id == "test123"


async def test_knowledge_base_add_and_retrieve():
    """Test full knowledge base workflow."""
    print("\n=== Testing KnowledgeBase Add & Retrieve ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        file_path = os.path.join(tmpdir, "test_kb.json")
        backend = FileStorageBackend(file_path=file_path)
        deduplicator = Deduplicator()
        kb = KnowledgeBaseImpl(storage_backend=backend, deduplicator=deduplicator)

        collected = CollectedInformation(
            information=[
                RelevantInfo(
                    tagline="OpenAI launches GPT-5",
                    source="https://news.com/openai-gpt5",
                    relevance_logic=RelevanceLogic(
                        reason="Major competitor product launch",
                        relevant_topics=["OpenAI", "Product Launch"],
                    ),
                ),
                RelevantInfo(
                    tagline="Anthropic raises funding",
                    source="https://news.com/anthropic-funding",
                    relevance_logic=RelevanceLogic(
                        reason="Competitor funding round",
                        relevant_topics=["Anthropic", "Funding"],
                    ),
                ),
            ]
        )

        await kb.add_information(collected)
        pending_count = await kb.get_pending_count()
        print(f"  Added 2 items, pending count: {pending_count}")

        await kb.add_information(collected)
        pending_count_after_dup = await kb.get_pending_count()
        print(f"  Added same items again (duplicates), pending count: {pending_count_after_dup}")

        info_to_send = await kb.get_info_to_be_sent_out()
        print(f"  Retrieved {len(info_to_send.information)} items to send")

        pending_after_send = await kb.get_pending_count()
        print(f"  Pending count after retrieval: {pending_after_send}")

        info_to_send_again = await kb.get_info_to_be_sent_out()
        print(f"  Second retrieval: {len(info_to_send_again.information)} items (should be 0)")

        return (
            pending_count == 2
            and pending_count_after_dup == 2
            and len(info_to_send.information) == 2
            and pending_after_send == 0
            and len(info_to_send_again.information) == 0
        )


async def main():
    print("=" * 50)
    print("Knowledge Base Module Tests")
    print("=" * 50)

    tests = [
        ("Deduplicator", test_deduplicator),
        ("FileStorageBackend", test_storage_backend),
        ("KnowledgeBase Add & Retrieve", test_knowledge_base_add_and_retrieve),
    ]

    results = {}
    for name, test_fn in tests:
        try:
            result = await test_fn()
            results[name] = result
            print(f"✓ {name}: PASSED" if result else f"✗ {name}: FAILED")
        except Exception as e:
            results[name] = False
            print(f"✗ {name}: ERROR - {e}")

    print("\n" + "=" * 50)
    print("Summary:")
    passed = sum(1 for v in results.values() if v)
    print(f"  {passed}/{len(results)} tests passed")


if __name__ == "__main__":
    asyncio.run(main())
