from typing import List
from dependency_injector.wiring import inject, Provide
from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.team_info_processor.domain.team_data_parser import TeamDataParser
from ai_market_analyst.domain.interfaces.team_info_processor import TeamInfoProcessor


class WorkpathTeamProcessor(TeamInfoProcessor):
    """Processes team data from YAML files using a TeamDataParser"""

    @inject
    def __init__(self, parser: TeamDataParser = Provide["workpath_team_parser"]):
        self.parser = parser

    async def get_info_about_all_teams(self) -> List[TeamInfo]:
        """Get all teams from the data source
        
        Returns:
            List[TeamInfo]: List of all team information
        """
        all_teams = self.parser.parse()
        return all_teams
