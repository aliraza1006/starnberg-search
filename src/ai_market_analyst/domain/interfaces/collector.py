from abc import ABC, abstractmethod
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.expert_input import ExpertInput
from ai_market_analyst.domain.data.company_info import CompanyInfo
from typing import Optional
from ai_market_analyst.domain.data.collected_information import CollectedInformation

class Collector(ABC):
    @abstractmethod
    async def collect(
        self, 
        team_info_aggregate: TeamInfoAggregate,
        expert_input: Optional[ExpertInput],
        company_info: Optional[CompanyInfo]
        ) -> CollectedInformation:
        pass
