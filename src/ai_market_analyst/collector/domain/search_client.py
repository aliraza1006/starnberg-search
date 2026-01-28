from abc import ABC, abstractmethod
from typing import List, Optional

from pydantic import BaseModel


class SearchResult(BaseModel):
    title: str
    url: str
    content: str
    published_date: Optional[str] = None
    score: float = 0.0


class SearchClient(ABC):
    @abstractmethod
    async def search(self, query: str, max_results: int = 10) -> List[SearchResult]:
        pass
