"""
Pytest tests for WorkpathTeamParser

Tests the parser's ability to read YAML files and convert them to TeamInfo objects,
including handling Ruby-tagged YAML exports from Rails.
"""
import pytest
from pathlib import Path
from ai_market_analyst.team_info_processor.implementation.workpath_team_parser import WorkpathTeamParser
from ai_market_analyst.team_info_processor.domain.team_data_parser import TeamDataParser
from ai_market_analyst.domain.data.team_info import TeamInfo


class TestWorkpathTeamParserInterface:
    """Tests for interface compliance"""
    
    def test_implements_team_data_parser_interface(self):
        """Test that WorkpathTeamParser implements TeamDataParser interface"""
        parser = WorkpathTeamParser(yaml_file_path="dummy.yml")
        
        assert isinstance(parser, TeamDataParser)
    
    def test_has_parse_method(self):
        """Test that parser has the required parse method"""
        parser = WorkpathTeamParser(yaml_file_path="dummy.yml")
        
        assert hasattr(parser, 'parse')
        assert callable(parser.parse)


class TestWorkpathTeamParserBasicParsing:
    """Tests for basic YAML parsing functionality"""
    
    def test_parses_simple_team_yaml(self, tmp_path):
        """Test parsing a simple YAML file with one team"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("""
team1:
  id: 1
  lead_id: 101
  name: "Product Team"
  parents: []
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        teams = parser.parse()
        
        assert len(teams) == 1
        assert teams[0].data['id'] == 1
        assert teams[0].data['lead_id'] == 101
        assert teams[0].data['name'] == "Product Team"
        assert teams[0].data['parents'] == []
    
    def test_parses_multiple_teams(self, tmp_path):
        """Test parsing a YAML file with multiple teams"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("""
team1:
  id: 1
  lead_id: 101
  name: "Team Alpha"
  parents: []
team2:
  id: 2
  lead_id: 102
  name: "Team Beta"
  parents: [1]
team3:
  id: 3
  lead_id: 103
  name: "Team Gamma"
  parents: [1, 2]
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        teams = parser.parse()
        
        assert len(teams) == 3
        assert teams[0].data['id'] == 1
        assert teams[1].data['id'] == 2
        assert teams[2].data['id'] == 3
        assert teams[2].data['parents'] == [1, 2]
    
    def test_returns_list_of_team_info_objects(self, tmp_path):
        """Test that parse returns a list of TeamInfo objects"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("""
team1:
  id: 1
  lead_id: 101
  name: "Team"
  parents: []
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        teams = parser.parse()
        
        assert isinstance(teams, list)
        assert all(isinstance(team, TeamInfo) for team in teams)


class TestWorkpathTeamParserFiltering:
    """Tests that parser preserves extra fields while validating required ones"""
    
    def test_only_extracts_specified_fields(self, tmp_path):
        """Test that parser preserves extra fields alongside required ones"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("""
team1:
  id: 1
  lead_id: 101
  name: "Product Team"
  parents: []
  deleted_at: null
  report_enabled: true
  description: "Some description"
  archived_at: null
  nesting_level: 1
  external_id: "EXT-001"
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        teams = parser.parse()
        
        team_data = teams[0].data
        
        # Should have these fields
        assert 'id' in team_data
        assert 'lead_id' in team_data
        assert 'name' in team_data
        assert 'parents' in team_data
        
        # Extra fields should be preserved
        assert 'deleted_at' in team_data
        assert 'report_enabled' in team_data
        assert 'description' in team_data
        assert 'archived_at' in team_data
        assert 'nesting_level' in team_data
        assert 'external_id' in team_data
    
    def test_filtered_fields_count(self, tmp_path):
        """Test that extra fields are preserved beyond the required set"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("""
team1:
  id: 1
  lead_id: 101
  name: "Team"
  parents: []
  extra_field_1: "value1"
  extra_field_2: "value2"
  extra_field_3: "value3"
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        teams = parser.parse()
        
        assert len(teams[0].data) > 4


class TestWorkpathTeamParserRubyTags:
    """Tests for handling Ruby-tagged YAML from Rails exports"""
    
    def test_handles_ruby_time_with_zone_tags(self, tmp_path):
        """Test that Ruby TimeWithZone tags are handled gracefully"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("""
team1:
  id: 1
  lead_id: 101
  name: "Team Alpha"
  parents: []
  archived_at: !ruby/object:ActiveSupport::TimeWithZone
    utc: 2025-09-23 18:36:43
    zone: America/Los_Angeles
  deleted_at: !ruby/object:ActiveSupport::TimeWithZone
    utc: 2025-01-15 10:00:00
    zone: UTC
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        teams = parser.parse()
        
        # Should successfully parse without errors
        assert len(teams) == 1
        assert teams[0].data['id'] == 1
        assert teams[0].data['name'] == "Team Alpha"
    
    def test_handles_nested_ruby_tags(self, tmp_path):
        """Test handling nested Ruby tags (TimeZone inside TimeWithZone)"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("""
team1:
  id: 1
  lead_id: 101
  name: "Team"
  parents: []
  archived_at: !ruby/object:ActiveSupport::TimeWithZone
    utc: 2025-09-23 18:36:43
    zone: !ruby/object:ActiveSupport::TimeZone
      name: America/Los_Angeles
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        teams = parser.parse()
        
        assert len(teams) == 1
        assert teams[0].data['id'] == 1
    
    def test_handles_ruby_hash_tags(self, tmp_path):
        """Test handling Ruby hash tags"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("""
team1:
  id: 1
  lead_id: 101
  name: "Team"
  parents: []
  metadata: !ruby/hash:HashWithIndifferentAccess
    key1: value1
    key2: value2
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        teams = parser.parse()
        
        assert len(teams) == 1


class TestWorkpathTeamParserEdgeCases:
    """Tests for edge cases and special scenarios"""
    
    def test_parses_empty_yaml_file(self, tmp_path):
        """Test parsing an empty YAML file"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        teams = parser.parse()
        
        assert teams == []
    
    def test_skips_null_teams(self, tmp_path):
        """Test that null team entries are skipped"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("""
team1:
  id: 1
  lead_id: 101
  name: "Team Alpha"
  parents: []
team2: null
team3:
  id: 3
  lead_id: 103
  name: "Team Gamma"
  parents: []
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        teams = parser.parse()
        
        # Should skip team2 (null)
        assert len(teams) == 2
        assert teams[0].data['id'] == 1
        assert teams[1].data['id'] == 3
    
    def test_handles_empty_parents_list(self, tmp_path):
        """Test handling teams with empty parents list"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("""
team1:
  id: 1
  lead_id: 101
  name: "Root Team"
  parents: []
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        teams = parser.parse()
        
        assert teams[0].data['parents'] == []
    
    def test_handles_complex_parents_structure(self, tmp_path):
        """Test handling complex parent structures"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("""
team1:
  id: 1
  lead_id: 101
  name: "Team"
  parents:
    - id: 10
      name: "Parent Team 1"
    - id: 20
      name: "Parent Team 2"
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        teams = parser.parse()
        
        assert len(teams[0].data['parents']) == 2
        assert teams[0].data['parents'][0]['id'] == 10


class TestWorkpathTeamParserErrorHandling:
    """Tests for error handling"""
    
    def test_raises_error_for_nonexistent_file(self):
        """Test that parser raises error for non-existent file"""
        parser = WorkpathTeamParser(yaml_file_path="/path/to/nonexistent/file.yml")
        
        with pytest.raises(FileNotFoundError):
            parser.parse()
    
    def test_raises_error_for_invalid_yaml(self, tmp_path):
        """Test that parser raises error for invalid YAML syntax"""
        yaml_file = tmp_path / "invalid.yml"
        yaml_file.write_text("""
team1:
  id: 1
  name: "Team
  parents: [
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        
        with pytest.raises(Exception):  # YAML parsing error
            parser.parse()
    
    def test_raises_error_for_missing_required_fields(self, tmp_path):
        """Test that parser raises error when required fields are missing"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("""
team1:
  id: 1
  name: "Team"
  # Missing lead_id and parents
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        
        with pytest.raises(KeyError):
            parser.parse()


class TestWorkpathTeamParserIntegration:
    """Integration tests with realistic data"""
    
    def test_parses_realistic_team_structure(self, tmp_path):
        """Test parsing a realistic team structure"""
        yaml_file = tmp_path / "teams.yml"
        yaml_file.write_text("""
team_1:
  id: 1
  name: "Platform"
  lead_id: 54
  deleted_at: null
  report_enabled: true
  report_interval_days: 7
  report_locale: en
  archived_at: null
  parent_id: 45
  parents:
    - id: 45
      name: "Product & Engineering"
  nesting_level: 2
  last_jira_sync_at: null
  kpi_enabled: true
  connect_id: "abc123"
  business_unit_id: 1
  description: "Platform team"
  description_updated_at: "2026-01-15 10:30:00"
  embedding: null
  external_id: "PLATFORM-001"

team_2:
  id: 2
  name: "Data Science"
  lead_id: 55
  deleted_at: null
  report_enabled: true
  report_interval_days: 7
  report_locale: en
  archived_at: null
  parent_id: null
  parents: []
  nesting_level: 1
  last_jira_sync_at: null
  kpi_enabled: true
  connect_id: "xyz789"
  business_unit_id: 2
  description: "ML and AI team"
  description_updated_at: "2026-01-10 14:20:00"
  embedding: null
  external_id: "DS-001"
""")
        
        parser = WorkpathTeamParser(yaml_file_path=str(yaml_file))
        teams = parser.parse()
        
        assert len(teams) == 2
        
        # Verify Platform team
        platform_team = teams[0]
        assert platform_team.data['id'] == 1
        assert platform_team.data['name'] == "Platform"
        assert platform_team.data['lead_id'] == 54
        assert len(platform_team.data['parents']) == 1
        assert platform_team.data['parents'][0]['id'] == 45
        
        # Verify Data Science team
        ds_team = teams[1]
        assert ds_team.data['id'] == 2
        assert ds_team.data['name'] == "Data Science"
        assert ds_team.data['lead_id'] == 55
        assert ds_team.data['parents'] == []
        
        # Verify extra fields are preserved
        assert 'description' in platform_team.data
        assert 'external_id' in ds_team.data
