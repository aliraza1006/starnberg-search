from typing import Optional

from pydantic import BaseModel

class CompanyInfo(BaseModel):
    name: Optional[str] = None
    strategy: str
    
    def to_prompt(self) -> str:
        """
        Convert company info to a formatted string suitable for prompt injection.
        
        Returns:
            Formatted string with all company information
        """
        parts = []
        
        if self.name:
            parts.append(f"Company Name: {self.name}")
        
        if self.strategy:
            parts.append(f"Strategy: {self.strategy}")
        
        return "\n".join(parts)
