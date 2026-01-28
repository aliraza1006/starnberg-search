"""
Pytest configuration and shared fixtures
"""
import sys

from pathlib import Path
import pytest
import tempfile
import yaml


_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC_DIR = _REPO_ROOT / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))


@pytest.fixture
def sample_teams_yaml(tmp_path):
    """Create a sample teams YAML file for testing"""
    teams_data = {
        'teams_1': {
            'id': 1,
            'name': 'Product Engineering Team',
            'lead_id': 101,
            'deleted_at': None,
            'report_enabled': True,
            'report_interval_days': 7,
            'report_locale': 'en',
            'archived_at': None,
            'parent_id': None,
            'parents': [],
            'nesting_level': 1,
            'last_jira_sync_at': None,
            'kpi_enabled': True,
            'connect_id': 'abc123def456',
            'business_unit_id': 1,
            'description': 'Team focused on building core product features and APIs. Interested in backend technologies, microservices, and cloud infrastructure.',
            'description_updated_at': '2026-01-15 10:30:00',
            'embedding': None,
            'external_id': 'PROD-ENG-001'
        },
        'teams_2': {
            'id': 2,
            'name': 'Data Science Team',
            'lead_id': 102,
            'deleted_at': None,
            'report_enabled': True,
            'report_interval_days': 7,
            'report_locale': 'en',
            'archived_at': None,
            'parent_id': None,
            'parents': [],
            'nesting_level': 1,
            'last_jira_sync_at': None,
            'kpi_enabled': True,
            'connect_id': 'xyz789ghi012',
            'business_unit_id': 2,
            'description': 'Machine learning and AI research team. Focus areas include LLMs, computer vision, and data analytics.',
            'description_updated_at': '2026-01-10 14:20:00',
            'embedding': None,
            'external_id': 'DATA-SCI-001'
        },
        'teams_3': {
            'id': 3,
            'name': 'Frontend Web Team',
            'lead_id': 103,
            'deleted_at': None,
            'report_enabled': False,
            'report_interval_days': 7,
            'report_locale': 'en',
            'archived_at': None,
            'parent_id': None,
            'parents': [],
            'nesting_level': 1,
            'last_jira_sync_at': None,
            'kpi_enabled': True,
            'connect_id': 'mno345pqr678',
            'business_unit_id': 1,
            'description': 'Building beautiful user interfaces with React, TypeScript, and modern web technologies.',
            'description_updated_at': '2026-01-12 09:15:00',
            'embedding': None,
            'external_id': 'FRONTEND-001'
        },
        'teams_4': {
            'id': 4,
            'name': 'Legacy Systems Team (Archived)',
            'lead_id': 104,
            'deleted_at': None,
            'report_enabled': False,
            'report_interval_days': 7,
            'report_locale': 'en',
            'archived_at': '2025-09-23 18:36:43',
            'parent_id': None,
            'parents': [],
            'nesting_level': 1,
            'last_jira_sync_at': None,
            'kpi_enabled': False,
            'connect_id': 'stu901vwx234',
            'business_unit_id': 3,
            'description': 'Maintaining old systems. Team has been archived.',
            'description_updated_at': '2025-08-01 12:00:00',
            'embedding': None,
            'external_id': 'LEGACY-001'
        },
        'teams_5': {
            'id': 5,
            'name': 'DevOps & Infrastructure',
            'lead_id': 105,
            'deleted_at': None,
            'report_enabled': True,
            'report_interval_days': 7,
            'report_locale': 'en',
            'archived_at': None,
            'parent_id': None,
            'parents': [],
            'nesting_level': 1,
            'last_jira_sync_at': None,
            'kpi_enabled': True,
            'connect_id': 'jkl567mno890',
            'business_unit_id': 1,
            'description': 'Managing cloud infrastructure, CI/CD pipelines, Kubernetes clusters, and monitoring solutions.',
            'description_updated_at': '2026-01-18 16:45:00',
            'embedding': None,
            'external_id': 'DEVOPS-001'
        }
    }
    
    yaml_file = tmp_path / "teams_data.yaml"
    with open(yaml_file, 'w') as f:
        yaml.dump(teams_data, f, default_flow_style=False, sort_keys=False)
    
    return yaml_file


@pytest.fixture
def empty_teams_yaml(tmp_path):
    """Create an empty teams YAML file for testing"""
    teams_data = {}

    yaml_file = tmp_path / "empty_teams.yaml"
    with open(yaml_file, 'w') as f:
        yaml.dump(teams_data, f)

    return yaml_file
