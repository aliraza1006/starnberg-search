import json
import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List

from ai_market_analyst.knowledge_base.storage_model import StoredItem


class StorageBackend(ABC):
    @abstractmethod
    async def load_all(self) -> List[StoredItem]:
        pass

    @abstractmethod
    async def save_all(self, items: List[StoredItem]):
        pass


class FileStorageBackend(StorageBackend):
    def __init__(self, file_path: str | None = None):
        self._file_path = file_path or os.getenv(
            "KNOWLEDGE_BASE_FILE_PATH", "./data/knowledge_base.json"
        )

    async def load_all(self) -> List[StoredItem]:
        path = Path(self._file_path)
        if not path.exists():
            return []

        with open(path, "r") as f:
            data = json.load(f)

        return [StoredItem.model_validate(item) for item in data]

    async def save_all(self, items: List[StoredItem]):
        path = Path(self._file_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        data = [item.model_dump(mode="json") for item in items]

        with open(path, "w") as f:
            json.dump(data, f, indent=2, default=str)
