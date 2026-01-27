#!/usr/bin/env python3
"""Demo script to show how WorkpathTeamParser ingests teams.yml and outputs data (workpath-data version)"""

from ai_market_analyst.team_info_processor.workpath_team_parser_workpath_data import WorkpathTeamParser
from ai_market_analyst.domain.data.team_info import TeamInfo
import yaml
import json

def main():
    # Create parser instance with the teams YAML file
    yaml_file_path = "src/ai_market_analyst/domain/data/teams.yml"
    
    print("=" * 80)
    print("WORKPATH TEAM PARSER DEMO (workpath-data version)")
    print("=" * 80)
    print(f"\nReading from: {yaml_file_path}\n")
    
    # Use workpath-data logic: filter to only id, name, and parents
    with open(yaml_file_path, 'r') as file:
        data = yaml.safe_load(file)
    
    teams = []
    for team_key, team_data in data.items():
        if team_data is None:
            continue
        
        # Filter to only id, name, and parents (workpath-data approach)
        filtered_team_data = {
            "id": team_data["id"],
            "lead_id": team_data["lead_id"],
            "name": team_data["name"],
            "parents": team_data["parents"],
        }
        
        teams.append(TeamInfo(data=filtered_team_data))
    
    print(f"✓ Successfully parsed {len(teams)} teams\n")
    print("=" * 80)
    
    # Display each team's data (filtered version)
    for idx, team in enumerate(teams, 1):
        print(f"\n{'─' * 80}")
        print(f"TEAM #{idx}")
        print(f"{'─' * 80}")
        print(f"Team ID: {team.get_id()}")
        print(f"Team Name: {team.data.get('name', 'N/A')}")
        print(f"Parents: {team.data.get('parents', [])}")
        print(f"\nFiltered Team Data (workpath-data format):")
        print(json.dumps(team.data, indent=2, default=str))
    
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Total teams parsed: {len(teams)}")
    print(f"Team IDs: {[team.get_id() for team in teams]}")
    print("=" * 80)

if __name__ == "__main__":
    main()
