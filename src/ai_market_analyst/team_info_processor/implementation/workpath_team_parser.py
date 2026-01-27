from typing import List
from dependency_injector.wiring import inject, Provide
from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.team_info_processor.domain.team_data_parser import TeamDataParser
from ai_market_analyst.team_info_processor.implementation.ruby_compatible_loader import RubyCompatibleLoader
import yaml


class WorkpathTeamParser(TeamDataParser):
    """Reads YAML files with team data from Workpath format"""

    @inject
    def __init__(self, yaml_file_path: str = Provide["config.team_info_file_path"]):
        self.yaml_file_path = yaml_file_path

    def parse(self) -> List[TeamInfo]:
        """Reads YAML file and returns a list of TeamInfo objects
        
        Returns:
            List[TeamInfo]: List of parsed team information
        """
        with open(self.yaml_file_path, 'r') as file:
            data = yaml.load(file, Loader=RubyCompatibleLoader)

        teams = []
        
        # Handle empty YAML files (returns None)
        if data is None:
            return teams

        for team_key, team_data in data.items():
            if team_data is None:
                continue

            filtered_team_data = {
                "id": team_data["id"],
                "lead_id": team_data["lead_id"],
                "name": team_data["name"],
                "parents": team_data["parents"],
            }

            teams.append(TeamInfo(data=filtered_team_data))

        return teams
