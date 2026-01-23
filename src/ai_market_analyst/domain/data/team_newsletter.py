from pydantic import BaseModel
from typing import List
from ai_market_analyst.domain.data.collected_information import RelevantInfo

class TeamNewsletter(BaseModel):
    """Represents a newsletter for a specific team with their relevant information"""
    team_id: str
    relevant_info: List[RelevantInfo]
    
    # Optional fields that get populated during the writing process
    draft: str | None = None
    critique: str | None = None
    final_content: str | None = None
