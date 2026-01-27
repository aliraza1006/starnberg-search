import pytest
from pathlib import Path

from ai_market_analyst.multi_tenant.tenant_config import TenantConfig


class TestTenantConfig:
    """Tests for TenantConfig dataclass."""

    def test_create_tenant_config(self):
        """Test creating a TenantConfig with explicit values."""
        config = TenantConfig(
            tenant_id="test_tenant",
            name="Test Tenant",
            team_info_file_path="/path/to/teams.yml",
            team_info_aggregate_file_path="/path/to/aggregate.pkl",
            knowledge_base_file_path="/path/to/kb.json",
            emails_folder_path="/path/to/emails",
        )
        
        assert config.tenant_id == "test_tenant"
        assert config.name == "Test Tenant"
        assert config.team_info_file_path == "/path/to/teams.yml"
        assert config.team_info_aggregate_file_path == "/path/to/aggregate.pkl"
        assert config.knowledge_base_file_path == "/path/to/kb.json"
        assert config.emails_folder_path == "/path/to/emails"

    def test_from_base_dir_default(self):
        """Test creating TenantConfig with default base directory."""
        config = TenantConfig.from_base_dir("workpath")
        
        assert config.tenant_id == "workpath"
        assert config.name == "workpath"
        assert config.team_info_file_path == str(Path("./data/workpath/teams.yml"))
        assert config.team_info_aggregate_file_path == str(Path("./data/workpath/team_info_aggregate.pkl"))
        assert config.knowledge_base_file_path == str(Path("./data/workpath/knowledge_base.json"))
        assert config.emails_folder_path == str(Path("./data/workpath/emails"))

    def test_from_base_dir_custom(self):
        """Test creating TenantConfig with custom base directory."""
        config = TenantConfig.from_base_dir("acme", base_data_dir="/custom/data")
        
        assert config.tenant_id == "acme"
        assert config.name == "acme"
        assert config.team_info_file_path == str(Path("/custom/data/acme/teams.yml"))
        assert config.team_info_aggregate_file_path == str(Path("/custom/data/acme/team_info_aggregate.pkl"))
        assert config.knowledge_base_file_path == str(Path("/custom/data/acme/knowledge_base.json"))
        assert config.emails_folder_path == str(Path("/custom/data/acme/emails"))

    def test_ensure_directories_exist(self, tmp_path):
        """Test that ensure_directories_exist creates necessary directories."""
        base_dir = tmp_path / "tenant_data"
        config = TenantConfig.from_base_dir("test", base_data_dir=str(base_dir))
        
        config.ensure_directories_exist()
        
        assert (base_dir / "test").exists()
        assert (base_dir / "test" / "emails").exists()
