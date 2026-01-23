from pydantic import BaseModel
from typing import List, Optional

class CollectedInformation(BaseModel):
    information: List[RelevantInfo]

class RelevantInfo(BaseModel):
    tagline: str
    source: str
    relevance_logic: RelevanceLogic

class RelevanceLogic(BaseModel):
    reason: str
    relevent_topics: List[str]