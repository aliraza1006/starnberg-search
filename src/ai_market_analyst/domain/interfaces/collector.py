from abc import ABC, abstractmethod

from ai_market_analyst.domain.data.collected_information import CollectedInformation
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate


class Collector(ABC):
    @abstractmethod
    async def collect(
        self, 
        team_info_aggregate: TeamInfoAggregate,
        ) -> CollectedInformation:
        pass
