from pydantic import BaseModel
from typing import List, Dict
from ai_market_analyst.domain.data.topic import Topic

class TeamInfoAggregate(BaseModel):
    topics: List[Topic]
    teams_by_topic: Dict[str, List[str]] # Given Topic Name, return list of team ids
