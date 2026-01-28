from datetime import datetime
from typing import List

from dependency_injector.wiring import Provide, inject

from ai_market_analyst.domain.data.collected_information import CollectedInformation
from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut
from ai_market_analyst.domain.interfaces.knowledge_base import KnowledgeBase
from ai_market_analyst.knowledge_base.domain.storage_backend import StorageBackend
from ai_market_analyst.knowledge_base.domain.storage_model import ItemStatus, StoredItem
from ai_market_analyst.knowledge_base.implementation.deduplicator import Deduplicator


class KnowledgeBaseImpl(KnowledgeBase):
    @inject
    def __init__(self, storage_backend: StorageBackend = Provide["storage_backend"], deduplicator: Deduplicator = Provide["deduplicator"]):
        self._storage = storage_backend
        self._deduplicator = deduplicator

    async def add_information(self, information: CollectedInformation):
        existing_items = await self._storage.load_all()

        unique_items = self._deduplicator.filter_duplicates(
            information.information, existing_items
        )

        now = datetime.now()
        new_stored_items = [
            StoredItem(
                id=self._deduplicator.get_duplicate_key(item),
                relevant_info=item,
                status=ItemStatus.PENDING,
                created_at=now,
            )
            for item in unique_items
        ]

        all_items = existing_items + new_stored_items
        await self._storage.save_all(all_items)

    async def get_info_to_be_sent_out(self) -> InfoToBeSentOut:
        items = await self._storage.load_all()

        pending_items = [item for item in items if item.status == ItemStatus.PENDING]

        now = datetime.now()
        for item in items:
            if item.status == ItemStatus.PENDING:
                item.status = ItemStatus.DISSEMINATED
                item.disseminated_at = now

        await self._storage.save_all(items)

        return InfoToBeSentOut(
            information=[item.relevant_info for item in pending_items]
        )

    async def get_pending_count(self) -> int:
        items = await self._storage.load_all()
        return sum(1 for item in items if item.status == ItemStatus.PENDING)

    async def get_all_items(self) -> List[StoredItem]:
        return await self._storage.load_all()
