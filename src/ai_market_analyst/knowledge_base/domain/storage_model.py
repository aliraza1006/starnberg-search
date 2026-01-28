from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel

from ai_market_analyst.domain.data.collected_information import RelevantInfo


class ItemStatus(str, Enum):
    PENDING = "pending"
    DISSEMINATED = "disseminated"


class StoredItem(BaseModel):
    id: str
    relevant_info: RelevantInfo
    status: ItemStatus = ItemStatus.PENDING
    created_at: datetime
    disseminated_at: Optional[datetime] = None
