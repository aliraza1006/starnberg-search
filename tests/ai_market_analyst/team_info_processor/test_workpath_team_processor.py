"""
Pytest tests for WorkpathTeamProcessor

This test suite covers:
- Unit tests: Test the processor in isolation using mocks
- Integration tests: Test the processor with real parser and YAML files
- Error handling: Test edge cases and error scenarios
"""
from pathlib import Path
import pytest
from unittest.mock import Mock, MagicMock
from ai_market_analyst.team_info_processor.implementation.workpath_team_parser import WorkpathTeamParser
from ai_market_analyst.team_info_processor.implementation.workpath_team_processor import WorkpathTeamProcessor
from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.domain.interfaces.team_info_processor import TeamInfoProcessor


class TestWorkpathTeamProcessorUnit:
    """Unit tests for WorkpathTeamProcessor using mocks"""
    
    def test_implements_team_info_processor_interface(self):
        """Test that WorkpathTeamProcessor implements the TeamInfoProcessor interface"""
        mock_parser = Mock(spec=WorkpathTeamParser)
        processor = WorkpathTeamProcessor(mock_parser)
        
        assert isinstance(processor, TeamInfoProcessor)
    
    def test_processor_stores_parser_reference(self):
        """Test that processor stores reference to the parser"""
        mock_parser = Mock(spec=WorkpathTeamParser)
        processor = WorkpathTeamProcessor(mock_parser)
        
        assert processor.parser is mock_parser
    
    @pytest.mark.asyncio
    async def test_get_info_about_all_teams_calls_parser(self):
        """Test that get_info_about_all_teams delegates to parser.parse()"""
        mock_parser = Mock(spec=WorkpathTeamParser)
        mock_teams = [
            TeamInfo(data={
                'id': 1,
                'name': 'Team 1',
                'lead_id': 10,
                'parents': [],
                'description': 'Desc 1',
                'archived_at': None,
                'deleted_at': None,
            }),
            TeamInfo(data={
                'id': 2,
                'name': 'Team 2',
                'lead_id': 20,
                'parents': [],
                'description': 'Desc 2',
                'archived_at': None,
                'deleted_at': None,
            }),
        ]
        mock_parser.parse.return_value = mock_teams
        
        processor = WorkpathTeamProcessor(mock_parser)
        result = await processor.get_info_about_all_teams()
        
        # Verify parser was called exactly once
        mock_parser.parse.assert_called_once()
        
        # Verify result count and filtered shape
        assert len(result) == 2
        assert result[0].data == {
            'id': 1,
            'lead_id': 10,
            'name': 'Team 1',
            'parents': [],
            'description': 'Desc 1',
        }
    
    @pytest.mark.asyncio
    async def test_get_info_about_all_teams_returns_empty_list(self):
        """Test that processor returns empty list when parser returns empty list"""
        mock_parser = Mock(spec=WorkpathTeamParser)
        mock_parser.parse.return_value = []
        
        processor = WorkpathTeamProcessor(mock_parser)
        result = await processor.get_info_about_all_teams()
        
        assert result == []
        assert len(result) == 0
    
    @pytest.mark.asyncio
    async def test_get_info_about_all_teams_returns_correct_type(self):
        """Test that processor returns list of TeamInfo objects"""
        mock_parser = Mock(spec=WorkpathTeamParser)
        mock_teams = [
            TeamInfo(data={'id': 1, 'name': 'Team A', 'lead_id': 1, 'parents': [], 'description': 'A', 'archived_at': None, 'deleted_at': None}),
            TeamInfo(data={'id': 2, 'name': 'Team B', 'lead_id': 2, 'parents': [], 'description': 'B', 'archived_at': None, 'deleted_at': None}),
            TeamInfo(data={'id': 3, 'name': 'Team C', 'lead_id': 3, 'parents': [], 'description': 'C', 'archived_at': None, 'deleted_at': None}),
        ]
        mock_parser.parse.return_value = mock_teams
        
        processor = WorkpathTeamProcessor(mock_parser)
        result = await processor.get_info_about_all_teams()
        
        assert isinstance(result, list)
        for team in result:
            assert isinstance(team, TeamInfo)
    
    @pytest.mark.asyncio
    async def test_get_info_about_all_teams_preserves_parser_order(self):
        """Test that processor preserves the order of teams from parser"""
        mock_parser = Mock(spec=WorkpathTeamParser)
        mock_teams = [
            TeamInfo(data={'id': 5, 'name': 'Team 5', 'lead_id': 5, 'parents': [], 'description': 'Five', 'archived_at': None, 'deleted_at': None}),
            TeamInfo(data={'id': 1, 'name': 'Team 1', 'lead_id': 1, 'parents': [], 'description': 'One', 'archived_at': None, 'deleted_at': None}),
            TeamInfo(data={'id': 3, 'name': 'Team 3', 'lead_id': 3, 'parents': [], 'description': 'Three', 'archived_at': None, 'deleted_at': None}),
        ]
        mock_parser.parse.return_value = mock_teams
        
        processor = WorkpathTeamProcessor(mock_parser)
        result = await processor.get_info_about_all_teams()
        
        # Verify order is preserved
        assert result[0].data['id'] == 5
        assert result[1].data['id'] == 1
        assert result[2].data['id'] == 3
    
    @pytest.mark.asyncio
    async def test_processor_does_not_modify_parser_results(self):
        """Test that processor filters team data to expected fields"""
        mock_parser = Mock(spec=WorkpathTeamParser)
        original_team = TeamInfo(data={
            'id': 1,
            'name': 'Original Team',
            'lead_id': 10,
            'parents': [],
            'description': 'Special description',
            'archived_at': None,
            'deleted_at': None,
            'special_field': 'special_value',
        })
        mock_parser.parse.return_value = [original_team]
        
        processor = WorkpathTeamProcessor(mock_parser)
        result = await processor.get_info_about_all_teams()
        
        # Verify data is filtered to expected fields
        assert result[0].data == {
            'id': 1,
            'lead_id': 10,
            'name': 'Original Team',
            'parents': [],
            'description': 'Special description',
        }


class TestWorkpathTeamProcessorIntegration:
    """Integration tests with real parser and YAML files"""
    
    @pytest.mark.asyncio
    async def test_processor_with_real_parser_and_sample_data(self, sample_teams_yaml):
        """Test processor works with real parser and sample YAML data"""
        parser = WorkpathTeamParser(sample_teams_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        teams = await processor.get_info_about_all_teams()
        
        # Verify we got the expected number of teams
        assert len(teams) == 4
        
        # Verify all items are TeamInfo objects
        for team in teams:
            assert isinstance(team, TeamInfo)
            assert hasattr(team, 'data')
            assert isinstance(team.data, dict)
    
    @pytest.mark.asyncio
    async def test_processor_with_empty_yaml_file(self, empty_teams_yaml):
        """Test processor handles empty YAML file correctly"""
        parser = WorkpathTeamParser(empty_teams_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        teams = await processor.get_info_about_all_teams()
        
        assert teams == []
        assert len(teams) == 0
    
    @pytest.mark.asyncio
    async def test_processor_returns_teams_with_filtered_fields(self, sample_teams_yaml):
        """Test that processor returns teams with only filtered fields (id, lead_id, name, parents, description)"""
        parser = WorkpathTeamParser(sample_teams_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        teams = await processor.get_info_about_all_teams()
        
        # Check first team has ONLY the filtered fields
        first_team = teams[0]
        required_fields = ['id', 'lead_id', 'name', 'parents', 'description']
        
        for field in required_fields:
            assert field in first_team.data, f"Field '{field}' missing from team data"
        
        # Verify ONLY these fields are present (no extras)
        assert len(first_team.data) == 5
    
    @pytest.mark.asyncio
    async def test_processor_returns_correct_data_types(self, sample_teams_yaml):
        """Test that processor preserves correct data types for filtered fields"""
        parser = WorkpathTeamParser(sample_teams_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        teams = await processor.get_info_about_all_teams()
        first_team_data = teams[0].data
        
        # Verify data types for filtered fields only
        assert isinstance(first_team_data['id'], int)
        assert isinstance(first_team_data['lead_id'], int)
        assert isinstance(first_team_data['name'], str)
        assert isinstance(first_team_data['parents'], list)
        assert isinstance(first_team_data['description'], str)
    
    @pytest.mark.asyncio
    async def test_full_workflow_from_file_to_teams(self, sample_teams_yaml):
        """Test complete workflow: create parser -> create processor -> get teams"""
        # Step 1: Create parser
        parser = WorkpathTeamParser(sample_teams_yaml)
        assert parser is not None
        
        # Step 2: Create processor
        processor = WorkpathTeamProcessor(parser)
        assert processor is not None
        assert isinstance(processor, TeamInfoProcessor)
        
        # Step 3: Get all teams
        teams = await processor.get_info_about_all_teams()
        assert len(teams) == 4
        
        # Step 4: Verify data integrity (filtered fields only)
        for team in teams:
            assert isinstance(team, TeamInfo)
            assert 'id' in team.data
            assert 'lead_id' in team.data
            assert 'name' in team.data
            assert 'parents' in team.data
            assert 'description' in team.data
    
    @pytest.mark.asyncio
    async def test_processor_with_actual_teams_data_file(self):
        """Test processor with the actual teams_data.yaml file if it exists"""
        # Look for the real teams_data.yaml in the project root
        project_root = Path(__file__).parent.parent.parent.parent
        real_yaml = project_root / "teams_data.yaml"
        
        # Skip if file doesn't exist
        if not real_yaml.exists():
            pytest.skip("teams_data.yaml not found in project root")
        
        parser = WorkpathTeamParser(real_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        teams = await processor.get_info_about_all_teams()
        
        # Verify we got teams
        assert len(teams) > 0
        
        # Verify structure
        for team in teams:
            assert isinstance(team, TeamInfo)
            assert 'id' in team.data
            assert 'name' in team.data
            assert 'description' in team.data


class TestWorkpathTeamProcessorErrorHandling:
    """Test error handling and edge cases"""
    
    @pytest.mark.asyncio
    async def test_processor_handles_parser_exception(self):
        """Test that processor propagates exceptions from parser"""
        mock_parser = Mock(spec=WorkpathTeamParser)
        mock_parser.parse.side_effect = FileNotFoundError("YAML file not found")
        
        processor = WorkpathTeamProcessor(mock_parser)
        
        with pytest.raises(FileNotFoundError, match="YAML file not found"):
            await processor.get_info_about_all_teams()
    
    @pytest.mark.asyncio
    async def test_processor_handles_yaml_parsing_error(self):
        """Test that processor propagates YAML parsing errors"""
        mock_parser = Mock(spec=WorkpathTeamParser)
        mock_parser.parse.side_effect = ValueError("Invalid YAML format")
        
        processor = WorkpathTeamProcessor(mock_parser)
        
        with pytest.raises(ValueError, match="Invalid YAML format"):
            await processor.get_info_about_all_teams()
    
    @pytest.mark.asyncio
    async def test_processor_with_none_parser_raises_error(self):
        """Test that processor requires a valid parser"""
        with pytest.raises((TypeError, AttributeError)):
            processor = WorkpathTeamProcessor(None)
            await processor.get_info_about_all_teams()
    
    @pytest.mark.asyncio
    async def test_processor_handles_large_number_of_teams(self):
        """Test processor can handle a large number of teams"""
        mock_parser = Mock(spec=WorkpathTeamParser)
        # Create 1000 mock teams
        mock_teams = [
            TeamInfo(data={
                'id': i,
                'name': f'Team {i}',
                'lead_id': i,
                'parents': [],
                'description': f'Description {i}',
                'archived_at': None,
                'deleted_at': None,
            })
            for i in range(1000)
        ]
        mock_parser.parse.return_value = mock_teams
        
        processor = WorkpathTeamProcessor(mock_parser)
        result = await processor.get_info_about_all_teams()
        
        assert len(result) == 1000
        assert result[0].data['id'] == 0
        assert result[999].data['id'] == 999


class TestWorkpathTeamProcessorDataIntegrity:
    """Tests focused on data integrity and consistency"""
    
    @pytest.mark.asyncio
    async def test_multiple_calls_return_consistent_results(self, sample_teams_yaml):
        """Test that multiple calls to get_info_about_all_teams return consistent data"""
        parser = WorkpathTeamParser(sample_teams_yaml)
        processor = WorkpathTeamProcessor(parser)
        
        # Call multiple times
        teams1 = await processor.get_info_about_all_teams()
        teams2 = await processor.get_info_about_all_teams()
        teams3 = await processor.get_info_about_all_teams()
        
        # Verify consistency
        assert len(teams1) == len(teams2) == len(teams3) == 4
        
        # Verify same IDs in same order
        ids1 = [t.data['id'] for t in teams1]
        ids2 = [t.data['id'] for t in teams2]
        ids3 = [t.data['id'] for t in teams3]
        
        assert ids1 == ids2 == ids3
    
    @pytest.mark.asyncio
    async def test_processor_preserves_special_yaml_values(self, tmp_path):
        """Test that processor correctly handles special YAML values (null, empty, etc) for filtered fields"""
        yaml_content = """
teams_1:
  id: 1
  lead_id: 101
  name: "Team With Nulls"
  description: null
  archived_at: null
  parent_id: null
  parents: []
  embedding: null
"""
        yaml_file = tmp_path / "special_values.yaml"
        yaml_file.write_text(yaml_content)
        
        parser = WorkpathTeamParser(yaml_file)
        processor = WorkpathTeamProcessor(parser)
        
        teams = await processor.get_info_about_all_teams()
        
        assert len(teams) == 1
        team_data = teams[0].data
        
        # Verify filtered fields are present
        assert team_data['id'] == 1
        assert team_data['lead_id'] == 101
        assert team_data['name'] == "Team With Nulls"
        assert team_data['parents'] == []
        assert team_data['description'] is None
        
        # Verify non-filtered fields are NOT present
        assert 'archived_at' not in team_data
        assert 'embedding' not in team_data
