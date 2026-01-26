from ftplib import all_errors
from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.team_info_processor.workpath_team_parser import WorkpathTeamParser
from typing import List
from ai_market_analyst.domain.interfaces.team_info_processor import TeamInfoProcessor

class WorkpathTeamProcessor(TeamInfoProcessor):
    """Processes team data from YAML files"""

    def __init__(self, parser: WorkpathTeamParser):
        self.parser = parser

    async def get_info_about_all_teams(self) -> List[TeamInfo]:
        """Get all teams from the YAML file"""
        all_teams = self.parser.parse()

        return all_teams

