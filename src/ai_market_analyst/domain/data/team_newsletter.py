from pydantic import BaseModel
from typing import List
from ai_market_analyst.domain.data.collected_information import RelevantInfo

class TeamNewsletter(BaseModel):
    """Represents a newsletter for a specific team with their relevant information"""
    team_id: str
    relevant_info: List[RelevantInfo]
    final_content: str 
