from abc import ABC, abstractmethod

from ai_market_analyst.domain.data.team_info import TeamInfo
from typing import List

class TeamInfoProcessor(ABC):
    @abstractmethod
    async def get_info_about_all_teams(self) -> List[TeamInfo]:
        pass