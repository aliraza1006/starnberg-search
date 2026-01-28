"""
Pytest tests for TeamDataParser domain interface

Tests the abstract interface for team data parsing.
"""
from abc import ABC

import pytest

from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.team_info_processor.domain.team_data_parser import TeamDataParser


class TestTeamDataParserInterface:
    """Tests for the TeamDataParser abstract interface"""
    
    def test_is_abstract_class(self):
        """Test that TeamDataParser is an abstract base class"""
        assert issubclass(TeamDataParser, ABC)
    
    def test_cannot_instantiate_directly(self):
        """Test that abstract interface cannot be instantiated"""
        with pytest.raises(TypeError):
            TeamDataParser()
    
    def test_has_parse_method(self):
        """Test that interface defines parse method"""
        assert hasattr(TeamDataParser, 'parse')
    
    def test_parse_is_abstract(self):
        """Test that parse method is abstract"""
        assert hasattr(TeamDataParser.parse, '__isabstractmethod__')
        assert TeamDataParser.parse.__isabstractmethod__


class TestTeamDataParserConcreteImplementation:
    """Tests for concrete implementations of TeamDataParser"""
    
    def test_concrete_class_must_implement_parse(self):
        """Test that concrete classes must implement parse()"""
        # This should fail - doesn't implement parse()
        class InvalidParser(TeamDataParser):
            pass
        
        with pytest.raises(TypeError):
            InvalidParser()
    
    def test_valid_concrete_implementation(self):
        """Test that a valid concrete implementation can be created"""
        class ValidParser(TeamDataParser):
            def parse(self):
                return [TeamInfo(data={'id': 1, 'name': 'Test'})]
        
        # Should not raise error
        parser = ValidParser()
        assert isinstance(parser, TeamDataParser)
        
        # Should be able to call parse
        result = parser.parse()
        assert isinstance(result, list)
        assert len(result) == 1
    
    def test_parse_returns_list_of_team_info(self):
        """Test that parse method should return List[TeamInfo]"""
        class TestParser(TeamDataParser):
            def parse(self):
                return [
                    TeamInfo(data={'id': 1, 'name': 'Team 1'}),
                    TeamInfo(data={'id': 2, 'name': 'Team 2'}),
                ]
        
        parser = TestParser()
        result = parser.parse()
        
        assert isinstance(result, list)
        assert all(isinstance(item, TeamInfo) for item in result)
        assert len(result) == 2


class TestTeamDataParserPolymorphism:
    """Tests for polymorphic behavior"""
    
    def test_multiple_implementations_share_interface(self):
        """Test that multiple implementations can share the same interface"""
        class YamlParser(TeamDataParser):
            def parse(self):
                return [TeamInfo(data={'id': 1, 'source': 'yaml'})]
        
        class JsonParser(TeamDataParser):
            def parse(self):
                return [TeamInfo(data={'id': 2, 'source': 'json'})]
        
        class ApiParser(TeamDataParser):
            def parse(self):
                return [TeamInfo(data={'id': 3, 'source': 'api'})]
        
        parsers = [YamlParser(), JsonParser(), ApiParser()]
        
        # All should be instances of TeamDataParser
        for parser in parsers:
            assert isinstance(parser, TeamDataParser)
        
        # All should have parse method
        for parser in parsers:
            result = parser.parse()
            assert isinstance(result, list)
            assert len(result) == 1
    
    def test_can_use_parser_polymorphically(self):
        """Test that parsers can be used polymorphically"""
        class CsvParser(TeamDataParser):
            def parse(self):
                return [TeamInfo(data={'id': 100, 'name': 'CSV Team'})]
        
        def process_teams(parser: TeamDataParser):
            """Function that works with any TeamDataParser implementation"""
            teams = parser.parse()
            return [team.data['id'] for team in teams]
        
        parser = CsvParser()
        result = process_teams(parser)
        
        assert result == [100]


class TestTeamDataParserDocumentation:
    """Tests for interface documentation and type hints"""
    
    def test_parse_has_return_type_hint(self):
        """Test that parse method has proper return type annotation"""
        from typing import get_type_hints
        
        # Create a concrete implementation to check type hints
        class ConcreteParser(TeamDataParser):
            def parse(self):
                return []
        
        hints = get_type_hints(TeamDataParser.parse)
        assert 'return' in hints
    
    def test_interface_has_docstring(self):
        """Test that interface class has documentation"""
        assert TeamDataParser.__doc__ is not None
        assert len(TeamDataParser.__doc__.strip()) > 0
    
    def test_parse_method_has_docstring(self):
        """Test that parse method has documentation"""
        assert TeamDataParser.parse.__doc__ is not None
        assert len(TeamDataParser.parse.__doc__.strip()) > 0
