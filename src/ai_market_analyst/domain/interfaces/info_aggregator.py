from abc import ABC, abstractmethod
from typing import List

class InfoAggregator(ABC):
    @abstractmethod
    def aggregate_info(self):
        pass