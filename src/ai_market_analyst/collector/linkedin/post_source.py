from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class LinkedInPost(BaseModel):
    url: str
    text: str
    author_name: Optional[str] = None
    author_url: Optional[str] = None
    published_at: Optional[datetime] = None
    likes: Optional[int] = None
    comments: Optional[int] = None


class LinkedInPostSource(ABC):
    @abstractmethod
    async def fetch_posts(
        self,
        company_urls: List[str],
        scrape_until: Optional[datetime] = None,
        limit_per_source: Optional[int] = None,
        deep_scrape: bool = True,
    ) -> List[LinkedInPost]:
        pass
