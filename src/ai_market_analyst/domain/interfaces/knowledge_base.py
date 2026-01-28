from abc import ABC, abstractmethod

from ai_market_analyst.domain.data.collected_information import CollectedInformation
from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut


class KnowledgeBase(ABC):
    @abstractmethod
    async def add_information(self, information: CollectedInformation):
        pass
    
    @abstractmethod
    async def get_info_to_be_sent_out(self) -> InfoToBeSentOut:
        pass
    