import json
import os
from typing import Optional, List, Callable
from dependency_injector.wiring import inject, Provide

from agno.agent import Agent
from agno.models.azure.openai_chat import AzureOpenAI

from ai_market_analyst.domain.data.topic import Topic
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.domain.data.expert_input import ExpertInput
from ai_market_analyst.domain.data.collected_information import RelevantInfo, RelevanceLogic
from ai_market_analyst.collector.domain.search_client import SearchResult


class RelevanceEvaluator:
    @inject
    def __init__(
        self,
        azure_openai_model_id: str = Provide["config.azure_openai_model_id"],
        agent_factory: Optional[Callable[[Optional[str]], Agent]] = None
    ):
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

    async def evaluate(
        self,
        result: SearchResult,
        topic: Topic,
        company_info: Optional[CompanyInfo] = None,
        expert_input: Optional[ExpertInput] = None,
    ) -> Optional[RelevantInfo]:
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(result, topic, company_info, expert_input)

        agent = self._agent_factory(system_prompt)
        response = await agent.arun(input=user_prompt)
        response_text = response.content or ""

        return self._parse_response(response_text, result, topic)

    def _build_system_prompt(self) -> str:
        return """You are a relevance evaluator for COMPETITIVE INTELLIGENCE.
Your task is to determine if a news article contains actionable information about COMPETITORS and explain WHY it matters strategically.

FOCUS: Only mark articles as relevant if they contain concrete information about competitor activities:
- Pricing changes or new pricing strategies
- Product launches, updates, or discontinuations
- Partnerships, acquisitions, or market expansions
- Funding rounds or financial news
- Leadership changes or organizational restructuring
- Strategic announcements or market positioning

You must output a JSON object with this exact structure:
{
    "is_relevant": true/false,
    "tagline": "A concise summary focusing on the competitor action (1-2 sentences)",
    "reason": "Explanation of the competitive threat or opportunity this represents",
    "relevant_topics": ["topic1", "topic2"]
}

Rules:
- Be STRICT: only mark as relevant if it's actual competitor news with strategic value
- Reject general industry news that doesn't mention specific competitor actions
- The "reason" must explain the competitive implication (threat, opportunity, or market shift)
- "relevant_topics" should list the competitive aspects addressed
- If not relevant, set is_relevant to false and leave other fields empty
- Output ONLY the JSON object, no other text"""

    def _build_user_prompt(
        self,
        result: SearchResult,
        topic: Topic,
        company_info: Optional[CompanyInfo],
        expert_input: Optional[ExpertInput],
    ) -> str:
        parts = [
            f"Strategic Topic: {topic.name}",
            f"\nNews Article:",
            f"Title: {result.title}",
            f"Content: {result.content}",
            f"Source: {result.url}",
        ]

        if company_info:
            parts.append(f"\nCompany Strategy Context: {company_info.strategy}")

        if expert_input:
            parts.append(f"\nExpert Guidelines: {expert_input.guidelines}")

        parts.append("\nEvaluate if this news is relevant to the strategic topic and explain why.")

        return "\n".join(parts)

    def _parse_response(
        self,
        response: str,
        result: SearchResult,
        topic: Topic,
    ) -> Optional[RelevantInfo]:
        response = response.strip()
        if response.startswith("```"):
            lines = response.split("\n")
            response = "\n".join(lines[1:-1])

        try:
            data = json.loads(response)

            if not data.get("is_relevant", False):
                return None

            return RelevantInfo(
                tagline=data.get("tagline", result.title),
                source=result.url,
                relevance_logic=RelevanceLogic(
                    reason=data.get("reason", ""),
                    relevent_topics=data.get("relevant_topics", [topic.name]),
                ),
            )
        except json.JSONDecodeError:
            return None
