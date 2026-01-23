from abc import ABC, abstractmethod
from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut

class DisseminationEngine(ABC):
    @abstractmethod
    def disseminate(self, info_to_be_sent_out: InfoToBeSentOut):
        pass