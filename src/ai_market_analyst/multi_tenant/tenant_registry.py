import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Any

import yaml

from ai_market_analyst.multi_tenant.tenant_config import TenantConfig


DEFAULT_CONFIG_PATH = "./tenants.yml"


class TenantRegistry:
    """
    Registry for managing multiple tenants.
    
    Tenants are configured via a YAML file (default: ./tenants.yml).
    
    Example tenants.yml:
    ```yaml
    base_data_dir: ./data
    
    tenants:
      workpath:
        name: Workpath Inc.
        # Optional custom paths (defaults to {base_data_dir}/{tenant_id}/...)
        # team_info_file_path: ./data/workpath/custom_teams.yml
        # Environment variables are supported: $VAR or ${VAR}
        # team_info_file_path: $CUSTOM_TEAMS_PATH
      
      acme:
        name: Acme Corporation
    ```
    """
    
    def __init__(self, config_path: Optional[str] = None):
        self._tenants: Dict[str, TenantConfig] = {}
        self._config_path = config_path or os.getenv("TENANTS_CONFIG_PATH", DEFAULT_CONFIG_PATH)
        self._load_from_yaml()
    
    def _load_from_yaml(self) -> None:
        """Load tenant configurations from YAML file."""
        config_file = Path(self._config_path)
        if not config_file.exists():
            return
        
        with open(config_file, 'r') as f:
            config = yaml.safe_load(f) or {}
        
        base_data_dir = config.get("base_data_dir", "./data")
        tenants_config = config.get("tenants", {})
        
        for tenant_id, tenant_data in tenants_config.items():
            self._tenants[tenant_id] = self._parse_tenant_config(
                tenant_id, tenant_data or {}, base_data_dir
            )
    
    def _expand_env_vars(self, value: str) -> str:
        """
        Expand environment variables in a string.
        
        Supports both $VAR and ${VAR} syntax.
        If the env var is not set, the original placeholder is kept.
        """
        if not isinstance(value, str):
            return value
        
        # Pattern matches $VAR or ${VAR}
        pattern = r'\$\{([^}]+)\}|\$([A-Za-z_][A-Za-z0-9_]*)'
        
        def replace(match):
            var_name = match.group(1) or match.group(2)
            return os.getenv(var_name, match.group(0))
        
        return re.sub(pattern, replace, value)
    
    def _parse_tenant_config(self, tenant_id: str, data: Dict[str, Any], base_data_dir: str) -> TenantConfig:
        """Parse configuration for a specific tenant from YAML data."""
        default_config = TenantConfig.from_base_dir(tenant_id, base_data_dir)
        
        return TenantConfig(
            tenant_id=tenant_id,
            name=data.get("name", tenant_id),
            team_info_file_path=self._expand_env_vars(data.get(
                "team_info_file_path", 
                default_config.team_info_file_path
            )),
            team_info_aggregate_file_path=self._expand_env_vars(data.get(
                "team_info_aggregate_file_path",
                default_config.team_info_aggregate_file_path
            )),
            knowledge_base_file_path=self._expand_env_vars(data.get(
                "knowledge_base_file_path",
                default_config.knowledge_base_file_path
            )),
            emails_folder_path=self._expand_env_vars(data.get(
                "emails_folder_path",
                default_config.emails_folder_path
            )),
        )
    
    def get_tenant(self, tenant_id: str) -> Optional[TenantConfig]:
        """Get configuration for a specific tenant."""
        return self._tenants.get(tenant_id)
    
    def get_all_tenants(self) -> List[TenantConfig]:
        """Get all registered tenant configurations."""
        return list(self._tenants.values())
    
    def get_tenant_ids(self) -> List[str]:
        """Get all registered tenant IDs."""
        return list(self._tenants.keys())
    
    def register_tenant(self, config: TenantConfig) -> None:
        """Manually register a tenant configuration."""
        self._tenants[config.tenant_id] = config
    
    def has_tenant(self, tenant_id: str) -> bool:
        """Check if a tenant is registered."""
        return tenant_id in self._tenants


# Global registry instance
_registry: Optional[TenantRegistry] = None


def get_tenant_registry() -> TenantRegistry:
    """Get or create the global tenant registry."""
    global _registry
    if _registry is None:
        _registry = TenantRegistry()
    return _registry


def reset_tenant_registry() -> None:
    """Reset the global tenant registry (useful for testing)."""
    global _registry
    _registry = None
