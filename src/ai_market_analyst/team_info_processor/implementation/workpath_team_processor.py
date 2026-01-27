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

    def _filter_teams(self, teams: List[TeamInfo]) -> List[TeamInfo]:
        """Filter out teams with empty lead_id"""
        filtered_teams = []
        for team in teams:
            if team.data.get("lead_id", None) is None:
                continue
            if team.data.get("archived_at", None) is not None:
                continue
            if team.data.get("deleted_at", None) is not None:
                continue
                
            team.data = {
                "id": team.data["id"],
                "lead_id": team.data["lead_id"],
                "name": team.data["name"],
                "parents": team.data["parents"],
                "description": team.data["description"],
            }
            filtered_teams.append(team)
        return filtered_teams

    async def get_info_about_all_teams(self) -> List[TeamInfo]:
        """Get all teams from the data source
        
        Returns:
            List[TeamInfo]: List of all team information
        """
        all_teams = self.parser.parse()
        
        filtered_teams = self._filter_teams(all_teams)
        
        return filtered_teams
