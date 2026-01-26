from abc import ABC, abstractmethod
from typing import List
from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut
from ai_market_analyst.domain.data.team_newsletter import TeamNewsletter

class DisseminationEngine(ABC):
    @abstractmethod
    async def disseminate(self, info_to_be_sent_out: InfoToBeSentOut) -> List[TeamNewsletter]:
        pass
