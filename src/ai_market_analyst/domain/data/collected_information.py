from typing import List, Optional

from pydantic import BaseModel


class RelevanceLogic(BaseModel):
    reason: str
    relevant_topics: List[str]
    relevance_score: Optional[float] = None
    
    def get_full_summary(self) -> str:
        """Returns a complete formatted summary of the relevance logic."""
        return f"{self.relevance_score:.0f}% | {", ".join(self.relevant_topics)} | {self.reason}"


class RelevantInfo(BaseModel):
    tagline: str
    source: str
    relevance_logic: RelevanceLogic
    
    def get_full_summary(self) -> str:
        """Returns a complete formatted summary of this relevant information."""
        return f"{self.tagline} | {self.source} | {self.relevance_logic.get_full_summary()}"


class CollectedInformation(BaseModel):
    information: List[RelevantInfo]
