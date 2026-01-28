import os
import pytest
from pathlib import Path

from ai_market_analyst.multi_tenant.tenant_registry import (
    TenantRegistry,
    get_tenant_registry,
    reset_tenant_registry,
)
from ai_market_analyst.multi_tenant.tenant_config import TenantConfig


@pytest.fixture
def sample_yaml_config(tmp_path):
    """Create a sample tenants.yml file for testing."""
    config_file = tmp_path / "tenants.yml"
    config_file.write_text("""
base_data_dir: ./data

tenants:
  workpath:
    name: Workpath Inc.
  
  acme:
    name: Acme Corporation
    team_info_file_path: /custom/acme/teams.yml
""")
    return str(config_file)


@pytest.fixture
def env_var_yaml_config(tmp_path):
    """Create a tenants.yml file with environment variable references."""
    config_file = tmp_path / "tenants_env.yml"
    config_file.write_text("""
base_data_dir: ./data

tenants:
  tenant1:
    name: Tenant One
    team_info_file_path: $TEST_TEAMS_PATH
  
  tenant2:
    name: Tenant Two
    team_info_file_path: ${TEST_TEAMS_PATH_BRACES}
    knowledge_base_file_path: $UNDEFINED_VAR
""")
    return str(config_file)


@pytest.fixture(autouse=True)
def reset_registry():
    """Reset global registry before and after each test."""
    reset_tenant_registry()
    yield
    reset_tenant_registry()


class TestTenantRegistry:
    """Tests for TenantRegistry class."""

    def test_load_empty_config(self, tmp_path):
        """Test loading a non-existent config file returns empty registry."""
        registry = TenantRegistry(config_path=str(tmp_path / "nonexistent.yml"))
        
        assert registry.get_all_tenants() == []
        assert registry.get_tenant_ids() == []

    def test_load_yaml_config(self, sample_yaml_config):
        """Test loading tenants from YAML config."""
        registry = TenantRegistry(config_path=sample_yaml_config)
        
        assert len(registry.get_all_tenants()) == 2
        assert set(registry.get_tenant_ids()) == {"workpath", "acme"}

    def test_get_tenant(self, sample_yaml_config):
        """Test retrieving a specific tenant config."""
        registry = TenantRegistry(config_path=sample_yaml_config)
        
        workpath = registry.get_tenant("workpath")
        assert workpath is not None
        assert workpath.tenant_id == "workpath"
        assert workpath.name == "Workpath Inc."
        
        acme = registry.get_tenant("acme")
        assert acme is not None
        assert acme.tenant_id == "acme"
        assert acme.name == "Acme Corporation"
        assert acme.team_info_file_path == "/custom/acme/teams.yml"

    def test_get_nonexistent_tenant(self, sample_yaml_config):
        """Test getting a tenant that doesn't exist returns None."""
        registry = TenantRegistry(config_path=sample_yaml_config)
        
        assert registry.get_tenant("nonexistent") is None

    def test_has_tenant(self, sample_yaml_config):
        """Test checking if a tenant exists."""
        registry = TenantRegistry(config_path=sample_yaml_config)
        
        assert registry.has_tenant("workpath") is True
        assert registry.has_tenant("acme") is True
        assert registry.has_tenant("nonexistent") is False

    def test_register_tenant(self, tmp_path):
        """Test manually registering a tenant."""
        registry = TenantRegistry(config_path=str(tmp_path / "empty.yml"))
        
        config = TenantConfig(
            tenant_id="manual",
            name="Manual Tenant",
            team_info_file_path="/path/teams.yml",
            team_info_aggregate_file_path="/path/aggregate.pkl",
            knowledge_base_file_path="/path/kb.json",
            emails_folder_path="/path/emails",
        )
        registry.register_tenant(config)
        
        assert registry.has_tenant("manual")
        assert registry.get_tenant("manual") == config

    def test_default_paths_from_base_dir(self, sample_yaml_config):
        """Test that default paths are generated from base_data_dir."""
        registry = TenantRegistry(config_path=sample_yaml_config)
        
        workpath = registry.get_tenant("workpath")
        assert workpath.team_info_file_path == str(Path("./data/workpath/teams.yml"))
        assert workpath.knowledge_base_file_path == str(Path("./data/workpath/knowledge_base.json"))

    def test_custom_paths_override_defaults(self, sample_yaml_config):
        """Test that custom paths in YAML override defaults."""
        registry = TenantRegistry(config_path=sample_yaml_config)
        
        acme = registry.get_tenant("acme")
        assert acme.team_info_file_path == "/custom/acme/teams.yml"
        assert acme.knowledge_base_file_path == str(Path("./data/acme/knowledge_base.json"))


class TestEnvironmentVariableExpansion:
    """Tests for environment variable expansion in YAML config."""

    def test_expand_dollar_syntax(self, env_var_yaml_config, monkeypatch):
        """Test expanding $VAR syntax."""
        monkeypatch.setenv("TEST_TEAMS_PATH", "/env/path/teams.yml")
        monkeypatch.setenv("TEST_TEAMS_PATH_BRACES", "/env/braces/teams.yml")
        
        registry = TenantRegistry(config_path=env_var_yaml_config)
        
        tenant1 = registry.get_tenant("tenant1")
        assert tenant1.team_info_file_path == "/env/path/teams.yml"

    def test_expand_braces_syntax(self, env_var_yaml_config, monkeypatch):
        """Test expanding ${VAR} syntax."""
        monkeypatch.setenv("TEST_TEAMS_PATH", "/env/path/teams.yml")
        monkeypatch.setenv("TEST_TEAMS_PATH_BRACES", "/env/braces/teams.yml")
        
        registry = TenantRegistry(config_path=env_var_yaml_config)
        
        tenant2 = registry.get_tenant("tenant2")
        assert tenant2.team_info_file_path == "/env/braces/teams.yml"

    def test_undefined_var_keeps_placeholder(self, env_var_yaml_config, monkeypatch):
        """Test that undefined env vars keep the original placeholder."""
        monkeypatch.setenv("TEST_TEAMS_PATH", "/env/path/teams.yml")
        monkeypatch.setenv("TEST_TEAMS_PATH_BRACES", "/env/braces/teams.yml")
        monkeypatch.delenv("UNDEFINED_VAR", raising=False)
        
        registry = TenantRegistry(config_path=env_var_yaml_config)
        
        tenant2 = registry.get_tenant("tenant2")
        assert tenant2.knowledge_base_file_path == "$UNDEFINED_VAR"


class TestGlobalRegistry:
    """Tests for global registry functions."""

    def test_get_tenant_registry_singleton(self, sample_yaml_config, monkeypatch):
        """Test that get_tenant_registry returns the same instance."""
        monkeypatch.setenv("TENANTS_CONFIG_PATH", sample_yaml_config)
        
        registry1 = get_tenant_registry()
        registry2 = get_tenant_registry()
        
        assert registry1 is registry2

    def test_reset_tenant_registry(self, sample_yaml_config, monkeypatch):
        """Test that reset_tenant_registry clears the global instance."""
        monkeypatch.setenv("TENANTS_CONFIG_PATH", sample_yaml_config)
        
        registry1 = get_tenant_registry()
        reset_tenant_registry()
        registry2 = get_tenant_registry()
        
        assert registry1 is not registry2
