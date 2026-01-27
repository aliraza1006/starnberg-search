from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class TenantConfig:
    """Configuration for a single tenant."""
    
    tenant_id: str
    name: str
    
    team_info_file_path: str
    team_info_aggregate_file_path: str
    knowledge_base_file_path: str
    emails_folder_path: str
    
    @classmethod
    def from_base_dir(cls, tenant_id: str, base_data_dir: str = "./data") -> "TenantConfig":
        """
        Create a TenantConfig with default paths based on tenant_id.
        
        Default structure:
            {base_data_dir}/{tenant_id}/teams.yml
            {base_data_dir}/{tenant_id}/team_info_aggregate.pkl
            {base_data_dir}/{tenant_id}/knowledge_base.json
            {base_data_dir}/{tenant_id}/emails/
        """
        tenant_dir = Path(base_data_dir) / tenant_id
        
        return cls(
            tenant_id=tenant_id,
            name=tenant_id,
            team_info_file_path=str(tenant_dir / "teams.yml"),
            team_info_aggregate_file_path=str(tenant_dir / "team_info_aggregate.pkl"),
            knowledge_base_file_path=str(tenant_dir / "knowledge_base.json"),
            emails_folder_path=str(tenant_dir / "emails"),
        )
    
    def ensure_directories_exist(self) -> None:
        """Create all necessary directories for this tenant."""
        paths = [
            Path(self.team_info_file_path).parent,
            Path(self.team_info_aggregate_file_path).parent,
            Path(self.knowledge_base_file_path).parent,
            Path(self.emails_folder_path),
        ]
        for path in paths:
            path.mkdir(parents=True, exist_ok=True)
