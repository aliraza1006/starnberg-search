from typing import List
from dependency_injector.wiring import inject, Provide
from ai_market_analyst.domain.data.team_info import TeamInfo
import yaml


class WorkpathTeamParser:
    """Reads YAMLS files with team data"""

    @inject
    def __init__(self, yaml_file_path: str = Provide["config.team_info_file_path"]):
        self.yaml_file_path = yaml_file_path


    def parse(self) -> List[TeamInfo]:
        """Reads YAML file and returns a list of TeamInfo objects"""
        with open(self.yaml_file_path, 'r') as file:
            data = yaml.safe_load(file)

        teams = []

        for team_key, team_data in data.items():
            if team_data is None:
                continue

            team = TeamInfo(data=team_data)
            teams.append(team)

        return teams    

