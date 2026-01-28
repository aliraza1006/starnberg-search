from abc import ABC, abstractmethod
from typing import List

from ai_market_analyst.domain.data.team_info import TeamInfo


class TeamInfoProcessor(ABC):
    @abstractmethod
    async def get_info_about_all_teams(self) -> List[TeamInfo]:
        pass