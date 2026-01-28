from abc import ABC, abstractmethod
from typing import List

from ai_market_analyst.domain.data.team_info import TeamInfo


class TeamDataParser(ABC):
    """Abstract interface for parsing team data from various sources"""
    
    @abstractmethod
    def parse(self) -> List[TeamInfo]:
        """Parse team data and return a list of TeamInfo objects
        
        Returns:
            List[TeamInfo]: List of parsed team information
        """
        pass
