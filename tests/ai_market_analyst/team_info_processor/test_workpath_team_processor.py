"""
Pytest tests for team processor functionality
"""
from pathlib import Path
import pytest
from ai_market_analyst.team_info_processor.workpath_team_parser import WorkpathTeamParser
from ai_market_analyst.team_info_processor.workpath_team_processor import WorkpathTeamProcessor


class TestWorkpathTeamProcessor:
    """Test suite for WorkpathTeamProcessor"""
    
    def test_processor_creation_with_valid_file(self, sample_teams_yaml):
        """Test that processor can be created with valid YAML file"""
        parser = WorkpathTeamParser(sample_teams_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        assert processor is not None
        assert parser is not None
    
    def test_get_all_teams_returns_correct_count(self, sample_teams_yaml):
        """Test that get_info_about_all_teams returns all teams"""
        parser = WorkpathTeamParser(sample_teams_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        teams = processor.get_info_about_all_teams()
        
        assert len(teams) == 3
    
    def test_get_all_teams_returns_correct_data(self, sample_teams_yaml):
        """Test that teams have correct data structure"""
        parser = WorkpathTeamParser(sample_teams_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        teams = processor.get_info_about_all_teams()
        
        # Check first team
        first_team = teams[0]
        assert hasattr(first_team, 'data')
        assert 'id' in first_team.data
        assert 'name' in first_team.data
        assert 'description' in first_team.data
        assert 'report_enabled' in first_team.data
    
    def test_active_teams_filtering(self, sample_teams_yaml):
        """Test filtering of active (non-archived) teams"""
        parser = WorkpathTeamParser(sample_teams_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        teams = processor.get_info_about_all_teams()
        active_teams = [t for t in teams if not t.data.get('archived_at')]
        
        assert len(active_teams) == 2
        # Verify none of the active teams have archived_at set
        for team in active_teams:
            assert team.data.get('archived_at') is None
    
    def test_report_enabled_teams_filtering(self, sample_teams_yaml):
        """Test filtering of teams with reports enabled"""
        parser = WorkpathTeamParser(sample_teams_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        teams = processor.get_info_about_all_teams()
        report_enabled_teams = [t for t in teams if t.data.get('report_enabled')]
        
        assert len(report_enabled_teams) == 2
        # Verify all teams have report_enabled set to True
        for team in report_enabled_teams:
            assert team.data.get('report_enabled') is True
    
    def test_team_data_fields(self, sample_teams_yaml):
        """Test that team data contains expected fields"""
        parser = WorkpathTeamParser(sample_teams_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        teams = processor.get_info_about_all_teams()
        first_team_data = teams[0].data
        
        # Check expected fields exist
        assert 'id' in first_team_data
        assert 'name' in first_team_data
        assert 'description' in first_team_data
        assert 'report_enabled' in first_team_data
        
        # Check data types
        assert isinstance(first_team_data['id'], str)
        assert isinstance(first_team_data['name'], str)
        assert isinstance(first_team_data['description'], str)
        assert isinstance(first_team_data['report_enabled'], bool)
    
    def test_empty_teams_file(self, empty_teams_yaml):
        """Test processor handles empty teams file correctly"""
        parser = WorkpathTeamParser(empty_teams_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        teams = processor.get_info_about_all_teams()
        
        assert len(teams) == 0
        assert teams == []
    
    def test_archived_team_has_archived_at_field(self, sample_teams_yaml):
        """Test that archived teams have archived_at field set"""
        parser = WorkpathTeamParser(sample_teams_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        teams = processor.get_info_about_all_teams()
        archived_teams = [t for t in teams if t.data.get('archived_at')]
        
        assert len(archived_teams) == 1
        assert archived_teams[0].data['archived_at'] == '2024-01-01T00:00:00Z'


@pytest.mark.integration
class TestWorkpathTeamProcessorIntegration:
    """Integration tests for WorkpathTeamProcessor"""
    
    def test_full_workflow(self, sample_teams_yaml):
        """Test complete workflow from file to processed teams"""
        # Step 1: Create parser
        parser = WorkpathTeamParser(sample_teams_yaml)
        assert parser is not None
        
        # Step 2: Create processor
        processor = WorkpathTeamProcessor(parser)
        assert processor is not None
        
        # Step 3: Get all teams
        teams = processor.get_info_about_all_teams()
        assert len(teams) > 0
        
        # Step 4: Verify data integrity
        for team in teams:
            assert hasattr(team, 'data')
            data = team.data
            assert 'id' in data
            assert 'name' in data
            
        # Step 5: Generate summary
        active_teams = [t for t in teams if not t.data.get('archived_at')]
        report_enabled_teams = [t for t in teams if t.data.get('report_enabled')]
        
        assert len(teams) == 3
        assert len(active_teams) == 2
        assert len(report_enabled_teams) == 2
