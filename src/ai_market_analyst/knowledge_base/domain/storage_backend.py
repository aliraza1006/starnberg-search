from abc import ABC, abstractmethod
from typing import List

from ai_market_analyst.knowledge_base.domain.storage_model import StoredItem


class StorageBackend(ABC):
    @abstractmethod
    async def load_all(self) -> List[StoredItem]:
        pass

    @abstractmethod
    async def save_all(self, items: List[StoredItem]):
        pass