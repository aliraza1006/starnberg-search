from typing import List

import yaml
from dependency_injector.wiring import Provide, inject

from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.team_info_processor.domain.team_data_parser import TeamDataParser
from ai_market_analyst.team_info_processor.implementation.ruby_compatible_loader import RubyCompatibleLoader


class WorkpathTeamParser(TeamDataParser):
    """Reads YAML files with team data from Workpath format"""

    _required_fields = ("id", "lead_id", "name", "parents")

    @inject
    def __init__(self, yaml_file_path: str = Provide["tenant_config.provided.team_info_file_path"]):
        self.yaml_file_path = yaml_file_path

    def parse(self) -> List[TeamInfo]:
        """Reads YAML file and returns a list of TeamInfo objects
        
        Returns:
            List[TeamInfo]: List of parsed team information
        """
        with open(self.yaml_file_path, 'r', encoding='utf-8') as file:
            data = yaml.load(file, Loader=RubyCompatibleLoader)

        teams = []
        
        # Handle empty YAML files (returns None)
        if data is None:
            return teams

        for team_key, team_data in data.items():
            if team_data is None:
                continue
            if not isinstance(team_data, dict):
                raise TypeError(f"Team data for '{team_key}' must be a mapping")

            missing_fields = [field for field in self._required_fields if field not in team_data]
            if missing_fields:
                raise KeyError(f"Missing required fields for '{team_key}': {', '.join(missing_fields)}")

            if "description" not in team_data:
                team_data["description"] = None

            teams.append(TeamInfo(data=team_data))

        return teams
