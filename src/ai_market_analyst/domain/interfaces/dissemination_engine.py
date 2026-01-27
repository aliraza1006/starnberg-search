from abc import ABC, abstractmethod
from typing import List, Optional
from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut
from ai_market_analyst.domain.data.team_newsletter import TeamNewsletter
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate

class DisseminationEngine(ABC):
    @abstractmethod
    async def disseminate(self, info_to_be_sent_out: InfoToBeSentOut, team_info_aggregate: TeamInfoAggregate, company_info: Optional[CompanyInfo] = None) -> List[TeamNewsletter]:
        pass
