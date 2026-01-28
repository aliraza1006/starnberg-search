from abc import ABC, abstractmethod

from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate


class InfoAggregator(ABC):
    @abstractmethod
    async def get_team_info_aggregate(self) -> TeamInfoAggregate:
        pass