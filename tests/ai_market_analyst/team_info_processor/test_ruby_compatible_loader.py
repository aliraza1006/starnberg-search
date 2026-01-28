"""
Pytest tests for RubyCompatibleLoader

Tests the YAML loader's ability to handle Ruby-specific tags from Rails exports.
"""
import pytest
import yaml

from ai_market_analyst.team_info_processor.implementation.ruby_compatible_loader import RubyCompatibleLoader


class TestRubyCompatibleLoaderBasic:
    """Basic tests for RubyCompatibleLoader functionality"""
    
    def test_loader_inherits_from_safe_loader(self):
        """Test that RubyCompatibleLoader is a SafeLoader"""
        assert issubclass(RubyCompatibleLoader, yaml.SafeLoader)
    
    def test_loads_plain_yaml_without_ruby_tags(self):
        """Test that loader works with normal YAML (no Ruby tags)"""
        yaml_text = """
team:
  id: 1
  name: "Product Team"
  parents: [10, 20]
"""
        result = yaml.load(yaml_text, Loader=RubyCompatibleLoader)
        
        assert result['team']['id'] == 1
        assert result['team']['name'] == "Product Team"
        assert result['team']['parents'] == [10, 20]


class TestRubyCompatibleLoaderTimeWithZone:
    """Tests for handling ActiveSupport::TimeWithZone objects"""
    
    def test_extracts_utc_from_time_with_zone(self):
        """Test that TimeWithZone returns just the UTC timestamp"""
        yaml_text = """
archived_at: !ruby/object:ActiveSupport::TimeWithZone
  utc: 2025-09-23 18:36:43
  zone: America/Los_Angeles
"""
        result = yaml.load(yaml_text, Loader=RubyCompatibleLoader)
        
        # Should extract just the utc value
        import datetime
        assert isinstance(result['archived_at'], datetime.datetime)
        assert result['archived_at'].year == 2025
        assert result['archived_at'].month == 9
        assert result['archived_at'].day == 23
    
    def test_handles_nested_ruby_time_zone(self):
        """Test that nested TimeZone objects are also handled"""
        yaml_text = """
archived_at: !ruby/object:ActiveSupport::TimeWithZone
  utc: 2025-09-23 18:36:43
  zone: !ruby/object:ActiveSupport::TimeZone
    name: America/Los_Angeles
"""
        result = yaml.load(yaml_text, Loader=RubyCompatibleLoader)
        
        # Should still extract the utc value despite nested tags
        import datetime
        assert isinstance(result['archived_at'], datetime.datetime)
    
    def test_handles_null_time_with_zone(self):
        """Test handling when TimeWithZone is null"""
        yaml_text = """
archived_at: null
"""
        result = yaml.load(yaml_text, Loader=RubyCompatibleLoader)
        
        assert result['archived_at'] is None


class TestRubyCompatibleLoaderOtherRubyTypes:
    """Tests for handling other Ruby object types"""
    
    def test_handles_ruby_hash(self):
        """Test that Ruby hashes are converted to Python dicts"""
        yaml_text = """
metadata: !ruby/hash:HashWithIndifferentAccess
  key1: value1
  key2: value2
"""
        result = yaml.load(yaml_text, Loader=RubyCompatibleLoader)
        
        assert isinstance(result['metadata'], dict)
        assert result['metadata']['key1'] == 'value1'
        assert result['metadata']['key2'] == 'value2'
    
    def test_handles_ruby_array(self):
        """Test that Ruby arrays/sequences are handled"""
        yaml_text = """
items: !ruby/object:CustomArray
  - item1
  - item2
  - item3
"""
        result = yaml.load(yaml_text, Loader=RubyCompatibleLoader)
        
        assert isinstance(result['items'], list)
        assert len(result['items']) == 3
    
    def test_handles_ruby_scalar(self):
        """Test that Ruby scalar values are handled"""
        yaml_text = """
value: !ruby/string:UTF8String "test value"
"""
        result = yaml.load(yaml_text, Loader=RubyCompatibleLoader)
        
        assert result['value'] == "test value"


class TestRubyCompatibleLoaderComplexScenarios:
    """Tests for complex YAML scenarios with multiple Ruby tags"""
    
    def test_multiple_ruby_tags_in_same_document(self):
        """Test handling multiple different Ruby tags in one document"""
        yaml_text = """
team:
  id: 1
  name: "Team Alpha"
  archived_at: !ruby/object:ActiveSupport::TimeWithZone
    utc: 2025-09-23 18:36:43
    zone: America/LA
  metadata: !ruby/hash:HashWithIndifferentAccess
    owner: "John Doe"
    status: active
"""
        result = yaml.load(yaml_text, Loader=RubyCompatibleLoader)
        
        assert result['team']['id'] == 1
        import datetime
        assert isinstance(result['team']['archived_at'], datetime.datetime)
        assert isinstance(result['team']['metadata'], dict)
        assert result['team']['metadata']['owner'] == "John Doe"
    
    def test_list_of_teams_with_ruby_tags(self):
        """Test parsing a list of teams each with Ruby tags"""
        yaml_text = """
team1:
  id: 1
  archived_at: !ruby/object:ActiveSupport::TimeWithZone
    utc: 2025-01-15
team2:
  id: 2
  archived_at: !ruby/object:ActiveSupport::TimeWithZone
    utc: 2025-02-20
"""
        result = yaml.load(yaml_text, Loader=RubyCompatibleLoader)
        
        assert result['team1']['id'] == 1
        assert result['team2']['id'] == 2
        import datetime
        assert isinstance(result['team1']['archived_at'], datetime.date)
        assert isinstance(result['team2']['archived_at'], datetime.date)
    
    def test_deeply_nested_ruby_objects(self):
        """Test handling deeply nested Ruby objects"""
        yaml_text = """
data: !ruby/object:Outer
  inner: !ruby/object:Inner
    value: !ruby/object:DeepValue
      actual: 42
"""
        result = yaml.load(yaml_text, Loader=RubyCompatibleLoader)
        
        # Should handle recursive nesting
        assert isinstance(result['data'], dict)
        assert 'inner' in result['data']


class TestRubyCompatibleLoaderEdgeCases:
    """Tests for edge cases and error scenarios"""
    
    def test_empty_ruby_object(self):
        """Test handling empty Ruby objects"""
        yaml_text = """
empty: !ruby/object:EmptyClass {}
"""
        result = yaml.load(yaml_text, Loader=RubyCompatibleLoader)
        
        assert result['empty'] == {}
    
    def test_ruby_object_without_utc_key(self):
        """Test Ruby object that doesn't have 'utc' key returns whole mapping"""
        yaml_text = """
custom: !ruby/object:CustomObject
  field1: value1
  field2: value2
"""
        result = yaml.load(yaml_text, Loader=RubyCompatibleLoader)
        
        # Should return the whole mapping
        assert result['custom']['field1'] == 'value1'
        assert result['custom']['field2'] == 'value2'
    
    def test_mixed_ruby_and_normal_yaml(self):
        """Test document with both Ruby tags and normal YAML"""
        yaml_text = """
normal_field: "normal value"
ruby_field: !ruby/object:CustomObject
  data: "ruby data"
list_field:
  - item1
  - item2
"""
        result = yaml.load(yaml_text, Loader=RubyCompatibleLoader)
        
        assert result['normal_field'] == "normal value"
        assert result['ruby_field']['data'] == "ruby data"
        assert result['list_field'] == ['item1', 'item2']


class TestRubyCompatibleLoaderSafety:
    """Tests to ensure the loader is still safe (no code execution)"""
    
    def test_does_not_execute_arbitrary_code(self):
        """Test that loader doesn't execute arbitrary Python code"""
        # This would be dangerous with yaml.load() but should fail with our loader
        yaml_text = """
dangerous: !!python/object/apply:os.system
  - "echo hacked"
"""
        with pytest.raises(yaml.constructor.ConstructorError):
            yaml.load(yaml_text, Loader=RubyCompatibleLoader)
    
    def test_inherits_safeloader_restrictions(self):
        """Test that SafeLoader restrictions are maintained"""
        yaml_text = """
obj: !!python/object:__main__.MaliciousClass {}
"""
        with pytest.raises(yaml.constructor.ConstructorError):
            yaml.load(yaml_text, Loader=RubyCompatibleLoader)
