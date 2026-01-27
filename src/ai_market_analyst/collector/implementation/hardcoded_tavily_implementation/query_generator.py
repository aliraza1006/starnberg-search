import json
import os
from typing import List, Optional, Callable
from dependency_injector.wiring import inject, Provide

from agno.agent import Agent
from agno.models.azure.openai_chat import AzureOpenAI

from ai_market_analyst.domain.data.topic import Topic
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.domain.data.expert_input import ExpertInput


class QueryGenerator:
    @inject
    def __init__(
        self, 
        queries_per_topic: int = 3,
        azure_openai_model_id: str = Provide["config.azure_openai_model_id"],
        agent_factory: Optional[Callable[[Optional[str]], Agent]] = None
    ):
        self._queries_per_topic = queries_per_topic
        self._azure_openai_model_id = azure_openai_model_id
        self._agent_factory = agent_factory or self._default_agent_factory
    
    def _default_agent_factory(self, instructions: Optional[str]) -> Agent:
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        
        if not api_key:
            raise ValueError("AZURE_OPENAI_API_KEY is required")
        if not azure_endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT is required")
        
        return Agent(
            model=AzureOpenAI(
                id=self._azure_openai_model_id,
                api_key=api_key,
                azure_endpoint=azure_endpoint,
                api_version="2024-10-21"
            ),
            instructions=instructions,
            markdown=False
        )

    async def generate_queries(
        self,
        topic: Topic,
        company_info: Optional[CompanyInfo] = None,
        expert_input: Optional[ExpertInput] = None,
    ) -> List[str]:
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(topic, company_info, expert_input)

        agent = self._agent_factory(system_prompt)
        response = await agent.arun(input=user_prompt)
        response_text = response.content or ""

        return self._parse_response(response_text)

    def _build_system_prompt(self) -> str:
        return f"""You are a search query generator for competitive intelligence.
Your task is to transform strategic topics into concrete, competitor-focused search queries.

FOCUS: You are specifically looking for NEWS about COMPETITORS - their actions, announcements, pricing changes, product launches, partnerships, funding, leadership changes, and market moves.

Rules:
- Generate exactly {self._queries_per_topic} distinct search queries
- Queries MUST target competitor news and activities
- Be specific: include competitor names, product names, and actionable terms
- Examples of good queries:
  - "Competitor X announces price increase 2024"
  - "Company Y launches new product feature"
  - "Competitor Z funding round Series B"
  - "Company X CEO leadership change"
- Output ONLY a JSON array of strings, no other text

Example output:
["Competitor X price increase announcement", "Company Y new product launch 2024", "Competitor Z market expansion news"]"""

    def _build_user_prompt(
        self,
        topic: Topic,
        company_info: Optional[CompanyInfo],
        expert_input: Optional[ExpertInput],
    ) -> str:
        parts = [f"Topic: {topic.name}"]

        if company_info:
            parts.append(f"Company Strategy Context: {company_info.strategy}")

        if expert_input:
            parts.append(f"Expert Guidelines: {expert_input.guidelines}")

        parts.append(f"\nGenerate {self._queries_per_topic} news-oriented search queries for this topic.")

        return "\n".join(parts)

    def _parse_response(self, response: str) -> List[str]:
        response = response.strip()
        if response.startswith("```"):
            lines = response.split("\n")
            response = "\n".join(lines[1:-1])

        try:
            queries = json.loads(response)
            if isinstance(queries, list):
                return [str(q) for q in queries]
        except json.JSONDecodeError:
            pass

        return [response]
