from typing import Dict, List

from pydantic import BaseModel

from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.topic import Topic


class InternalTeamInfoAggregate(BaseModel):
    """
    Internal storage model that keeps full TeamInfo objects for equality checks.
    This is converted to the public TeamInfoAggregate (with only team IDs) when returned.
    """
    topics: List[Topic]
    teams_by_topic: Dict[str, List[TeamInfo]]  # Topic name -> list of TeamInfo objects
    
    def to_info_aggregate(self) -> TeamInfoAggregate:
        teams_by_topic_ids: Dict[str, List[str]] = {}
        for topic_name, teams in self.teams_by_topic.items():
            teams_by_topic_ids[topic_name] = [
                str(team.data.get("id", "")) for team in teams
            ]
        return TeamInfoAggregate(
            topics=self.topics,
            teams_by_topic=teams_by_topic_ids
        )
