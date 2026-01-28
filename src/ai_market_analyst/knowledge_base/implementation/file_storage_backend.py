import json
import os
from pathlib import Path
from typing import List
from dependency_injector.wiring import inject, Provide

from ai_market_analyst.knowledge_base.domain.storage_backend import StorageBackend
from ai_market_analyst.knowledge_base.domain.storage_model import StoredItem


class FileStorageBackend(StorageBackend):
    @inject
    def __init__(self, file_path: str = Provide["tenant_config.provided.knowledge_base_file_path"]):
        self._file_path = file_path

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
