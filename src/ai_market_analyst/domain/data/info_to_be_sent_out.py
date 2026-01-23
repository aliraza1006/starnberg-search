from pydantic import BaseModel
from typing import List
from ai_market_analyst.domain.data.collected_information import RelevantInfo

class InfoToBeSentOut(BaseModel):
    information: List[RelevantInfo]
    