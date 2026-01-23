"""
Test script to verify the team processor works correctly
"""
from pathlib import Path
from ai_market_analyst.team_info_processor.workpath_team_parser import WorkpathTeamParser
from ai_market_analyst.team_info_processor.workpath_team_processor import WorkpathTeamProcessor


def main():
    print("=" * 60)
    print("Testing Team Info Processor")
    print("=" * 60)
    
    # Step 1: Point to the YAML file
    yaml_file = Path("teams_data.yaml")
    print(f"\n1. Loading data from: {yaml_file}")
    
    # Step 2: Create the parser
    parser = WorkpathTeamParser(yaml_file)
    print("2. Parser created ✓")
    
    # Step 3: Create the processor
    processor = WorkpathTeamProcessor(parser)
    print("3. Processor created ✓")
    
    # Step 4: Get all teams
    print("\n4. Fetching teams...")
    teams = processor.get_info_about_all_teams()
    
    # Step 5: Display results
    print(f"\n{'=' * 60}")
    print(f"Found {len(teams)} teams:")
    print(f"{'=' * 60}\n")
    
    for i, team in enumerate(teams, 1):
        data = team.data
        print(f"Team {i}:")
        print(f"  ID: {data.get('id')}")
        print(f"  Name: {data.get('name')}")
        print(f"  Description: {data.get('description', 'No description')[:60]}...")
        print(f"  Report Enabled: {data.get('report_enabled')}")
        print(f"  Archived: {'Yes' if data.get('archived_at') else 'No'}")
        print()
    
    # Summary
    active_teams = [t for t in teams if not t.data.get('archived_at')]
    report_enabled_teams = [t for t in teams if t.data.get('report_enabled')]
    
    print(f"{'=' * 60}")
    print(f"Summary:")
    print(f"  Total teams: {len(teams)}")
    print(f"  Active teams: {len(active_teams)}")
    print(f"  Teams with reports enabled: {len(report_enabled_teams)}")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
