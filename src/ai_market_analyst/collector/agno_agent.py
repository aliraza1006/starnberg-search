import os
from typing import Optional, List, Dict

from agno.agent import Agent as AgnoAgentBase
from agno.models.azure import AzureOpenAI


class AgnoAgent:
    """Agent implementation using Agno with Azure OpenAI."""

    def __init__(
        self,
        model_id: str = "gpt-4o",
        api_key: str | None = None,
        azure_endpoint: str | None = None,
        api_version: str = "2024-10-21",
    ):
        self._api_key = api_key or os.getenv("AZURE_OPENAI_API_KEY")
        self._azure_endpoint = azure_endpoint or os.getenv("AZURE_OPENAI_ENDPOINT")
        self._api_version = api_version
        self._model_id = model_id

        if not self._api_key:
            raise ValueError("AZURE_OPENAI_API_KEY is required")
        if not self._azure_endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT is required")

        self._model = AzureOpenAI(
            id=self._model_id,
            api_key=self._api_key,
            azure_endpoint=self._azure_endpoint,
            api_version=self._api_version,
        )

    async def generate(self, user_prompt: str, system_prompt: Optional[str] = None) -> str:
        agent = AgnoAgentBase(
            model=self._model,
            instructions=system_prompt,
            markdown=False,
        )

        response = await agent.arun(input=user_prompt)
        return response.content or ""

    async def chat(self, messages: List[Dict[str, str]]) -> str:
        instructions = None
        user_messages = []

        for msg in messages:
            if msg.get("role") == "system":
                instructions = msg.get("content")
            else:
                user_messages.append(msg)

        agent = AgnoAgentBase(
            model=self._model,
            instructions=instructions,
            markdown=False,
        )

        last_user_msg = ""
        for msg in user_messages:
            if msg.get("role") == "user":
                last_user_msg = msg.get("content", "")

        response = await agent.arun(input=last_user_msg)
        return response.content or ""
