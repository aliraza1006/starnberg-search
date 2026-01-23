from abc import ABC, abstractmethod
from typing import Optional, List, Dict

class Agent(ABC):
    @abstractmethod
    async def generate(self, user_prompt: str, system_prompt: Optional[str] = None) -> str:
        pass

    @abstractmethod
    async def chat(self, messages: List[Dict[str, str]]) -> str:
        pass