from abc import ABC, abstractmethod

from ai_market_analyst.info_aggregator.domain.internal_storage import InternalTeamInfoAggregate


class TeamInfoAggregateRepository(ABC):
    @abstractmethod
    async def save(self, aggregate: InternalTeamInfoAggregate) -> None:
        pass
    
    @abstractmethod
    async def load(self) -> InternalTeamInfoAggregate:
        pass
