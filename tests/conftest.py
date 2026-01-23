"""
Pytest configuration and shared fixtures
"""
from pathlib import Path
import pytest
import tempfile
import yaml


@pytest.fixture
def sample_teams_yaml(tmp_path):
    """Create a sample teams YAML file for testing"""
    teams_data = {
        'team-001': {
            'id': 'team-001',
            'name': 'Engineering Team',
            'description': 'Core engineering team responsible for product development',
            'report_enabled': True,
            'archived_at': None,
            'members': ['user1', 'user2', 'user3']
        },
        'team-002': {
            'id': 'team-002',
            'name': 'Marketing Team',
            'description': 'Marketing and growth team',
            'report_enabled': True,
            'archived_at': None,
            'members': ['user4', 'user5']
        },
        'team-003': {
            'id': 'team-003',
            'name': 'Legacy Team',
            'description': 'Old archived team',
            'report_enabled': False,
            'archived_at': '2024-01-01T00:00:00Z',
            'members': []
        }
    }
    
    yaml_file = tmp_path / "teams_data.yaml"
    with open(yaml_file, 'w') as f:
        yaml.dump(teams_data, f)
    
    return yaml_file


@pytest.fixture
def empty_teams_yaml(tmp_path):
    """Create an empty teams YAML file for testing"""
    teams_data = {}
    
    yaml_file = tmp_path / "empty_teams.yaml"
    with open(yaml_file, 'w') as f:
        yaml.dump(teams_data, f)
    
    return yaml_file
