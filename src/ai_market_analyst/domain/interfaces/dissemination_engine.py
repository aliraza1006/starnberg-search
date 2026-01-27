from abc import ABC, abstractmethod
from typing import List, Optional
from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut
from ai_market_analyst.domain.data.team_newsletter import TeamNewsletter
from ai_market_analyst.domain.data.company_info import CompanyInfo

class DisseminationEngine(ABC):
    @abstractmethod
    async def disseminate(self, info_to_be_sent_out: InfoToBeSentOut, company_info: Optional[CompanyInfo] = None) -> List[TeamNewsletter]:
        pass
