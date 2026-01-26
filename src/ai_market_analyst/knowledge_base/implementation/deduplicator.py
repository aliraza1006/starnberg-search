import hashlib
from typing import List, Set

from ai_market_analyst.domain.data.collected_information import RelevantInfo
from ai_market_analyst.knowledge_base.domain.storage_model import StoredItem


class Deduplicator:
    def get_duplicate_key(self, item: RelevantInfo) -> str:
        """Generate a unique key for deduplication based on URL."""
        url = item.source.lower().strip()
        return hashlib.sha256(url.encode()).hexdigest()[:16]

    def is_duplicate(self, item: RelevantInfo, existing_items: List[StoredItem]) -> bool:
        """Check if item already exists based on URL."""
        item_key = self.get_duplicate_key(item)
        existing_keys: Set[str] = {stored.id for stored in existing_items}
        return item_key in existing_keys

    def filter_duplicates(
        self, items: List[RelevantInfo], existing_items: List[StoredItem]
    ) -> List[RelevantInfo]:
        """Filter out items that already exist in storage."""
        existing_keys: Set[str] = {stored.id for stored in existing_items}
        unique_items: List[RelevantInfo] = []
        seen_keys: Set[str] = set()

        for item in items:
            key = self.get_duplicate_key(item)
            if key not in existing_keys and key not in seen_keys:
                unique_items.append(item)
                seen_keys.add(key)

        return unique_items
