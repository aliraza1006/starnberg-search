import logging
import os
from typing import List, Optional

from agno.agent import Agent
from agno.models.azure.openai_chat import AzureOpenAI
from pydantic import BaseModel

from ai_market_analyst.domain.data.collected_information import CollectedInformation, RelevantInfo
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.domain.data.expert_input import ExpertInput
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate


class ScoredResult(BaseModel):
    source: str
    relevance_score: float


class ScoredResults(BaseModel):
    results: List[ScoredResult]


class RelevanceScorer:
    """
    Uses AI to score the relevance of collected information and filter by threshold.
    """
    
    def __init__(
        self,
        azure_openai_model_id: str,
        relevance_threshold: float = 0.75,
        company_info: Optional[CompanyInfo] = None,
        expert_input: Optional[ExpertInput] = None,
    ):
        self._azure_openai_model_id = azure_openai_model_id
        self._relevance_threshold = relevance_threshold
        self._company_info = company_info
        self._expert_input = expert_input
    
    def _create_scoring_agent(self) -> Agent:
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        
        if not api_key:
            raise ValueError("AZURE_OPENAI_API_KEY is required")
        if not azure_endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT is required")
        
        instructions = """You are a relevance scoring expert for competitive intelligence.

Your task is to evaluate each collected piece of information and assign a relevance score from 0 to 100.

SCORING CRITERIA:
- 90-100: Highly relevant - Direct competitor action with significant strategic implications
- 70-89: Relevant - Clear competitive intelligence value, actionable insights
- 50-69: Moderately relevant - Some competitive context but limited actionability  
- 30-49: Low relevance - Tangentially related, minimal strategic value
- 0-29: Not relevant - Off-topic, outdated, or not actionable

FACTORS TO CONSIDER:
1. Direct relevance to the company's competitive landscape
2. Recency and timeliness of the information
3. Actionability - can the company respond to this?
4. Strategic significance - does this impact market position?
5. Specificity - concrete details vs vague statements

Return scores for ALL results provided (as integers from 0 to 100)."""

        return Agent(
            model=AzureOpenAI(
                id=self._azure_openai_model_id,
                api_key=api_key,
                azure_endpoint=azure_endpoint,
                api_version="2024-10-21"
            ),
            instructions=instructions,
            response_model=ScoredResults,
            markdown=False,
        )
    
    def _build_scoring_prompt(
        self,
        information: List[RelevantInfo],
        team_info_aggregate: TeamInfoAggregate,
    ) -> str:
        parts = ["## Results to Score:"]
        
        for i, info in enumerate(information, 1):
            parts.append(f"\n### Result {i}")
            parts.append(f"**Source:** {info.source}")
            parts.append(f"**Tagline:** {info.tagline}")
            parts.append(f"**Reason:** {info.relevance_logic.reason}")
            parts.append(f"**Topics:** {', '.join(info.relevance_logic.relevant_topics)}")
        
        parts.append("\n## Context:")
        parts.append("### Strategic Topics:")
        for topic in team_info_aggregate.topics:
            parts.append(f"- {topic.name}")
        
        if self._company_info:
            parts.append(f"\n### Company: {self._company_info.name}")
            if self._company_info.strategy:
                parts.append(f"Strategy: {self._company_info.strategy}")
        
        if self._expert_input:
            parts.append(f"\n### Expert Guidelines:\n{self._expert_input.guidelines}")
        
        parts.append("\n## Instructions:")
        parts.append("Score each result's relevance (0-100). Return the source URL and score for each.")
        
        return "\n".join(parts)
    
    async def score_and_filter(
        self,
        collected_information: CollectedInformation,
        team_info_aggregate: TeamInfoAggregate,
    ) -> CollectedInformation:
        """
        Score all collected information and filter by relevance threshold.
        
        Args:
            collected_information: The collected information to score
            team_info_aggregate: Context about strategic topics
            
        Returns:
            CollectedInformation with scores added and low-relevance items filtered out
        """
        if not collected_information.information:
            return collected_information
        
        agent = self._create_scoring_agent()
        prompt = self._build_scoring_prompt(
            collected_information.information,
            team_info_aggregate,
        )
        
        response = await agent.arun(input=prompt)
        scored_results: ScoredResults = response.content
        
        score_map = {r.source: r.relevance_score for r in scored_results.results}
        
        filtered_results = []
        for info in collected_information.information:
            score = score_map.get(info.source)
            if score is not None:
                info.relevance_logic.relevance_score = score
                if score >= self._relevance_threshold:
                    filtered_results.append(info)
                    logging.info(f"RelevanceScorer: Kept '{info.tagline}' from {info.source} with score {score:.0f}%")
                else:
                    logging.info(
                        f"RelevanceScorer: Filtered out '{info.tagline}' from {info.source} "
                        f"with score {score:.0f}% (below threshold {self._relevance_threshold:.0f}%)"
                    )
            else:
                logging.warning(f"RelevanceScorer: No score returned for '{info.tagline}' from {info.source}, keeping it")
                filtered_results.append(info)
        
        logging.info(f"RelevanceScorer: Filtered {len(collected_information.information)} -> {len(filtered_results)} results")
        
        return CollectedInformation(information=filtered_results)
