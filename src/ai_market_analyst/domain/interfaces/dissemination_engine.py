from abc import ABC, abstractmethod
from typing import List, Optional

from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut
from ai_market_analyst.domain.data.team_newsletter import TeamNewsletter


class DisseminationEngine(ABC):
    @abstractmethod
    async def disseminate(self, info_to_be_sent_out: InfoToBeSentOut, team_ids_to_disseminate: Optional[List[str]] = None) -> List[TeamNewsletter]:
        pass
