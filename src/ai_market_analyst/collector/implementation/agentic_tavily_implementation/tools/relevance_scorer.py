import logging
import os
from datetime import datetime
from typing import Dict, List, Optional

from agno.agent import Agent
from agno.models.azure.openai_chat import AzureOpenAI
from dependency_injector.wiring import Provide, inject

from ai_market_analyst.domain.data.collected_information import CollectedInformation, RelevantInfo
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.domain.data.expert_input import ExpertInput
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate


class ScoreTracker:
    """Tracks scores submitted by the agent via the tool."""
    
    def __init__(self):
        self.scores: Dict[str, float] = {}
    
    def submit_scores(self, scores: Dict[str, int]) -> str:
        """Store the submitted scores."""
        self.scores = {source: float(score) for source, score in scores.items()}
        return f"Received scores for {len(self.scores)} results"


class RelevanceScorer:
    """
    Uses AI to score the relevance of collected information and filter by threshold.
    """
    
    @inject
    def __init__(
        self,
        azure_openai_model_id: str,
        relevance_threshold: float = 0.75,
        company_info: Optional[CompanyInfo] = None,
        expert_input: Optional[ExpertInput] = None,
        days_back: int = Provide["config.collector_number_of_days_back"],
    ):
        self._azure_openai_model_id = azure_openai_model_id
        self._relevance_threshold = relevance_threshold
        self._company_info = company_info
        self._expert_input = expert_input
        self._days_back = days_back
    
    def _create_scoring_agent(self, tracker: ScoreTracker) -> Agent:
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        
        if not api_key:
            raise ValueError("AZURE_OPENAI_API_KEY is required")
        if not azure_endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT is required")
        
        def submit_relevance_scores(scores: Optional[Dict[str, int]] = None) -> str:
            """
            Submit relevance scores for all results.
            
            This function MUST be called exactly once with scores for ALL results.
            
            Args:
                scores: A dictionary mapping source URL (string) to relevance score (integer 0-100).
                        Example: 
                        {
                            "scores": {
                                "https://example.com/article1": 85,
                                "https://example.com/article2": 45,
                                "https://example.com/article3": 92
                            }
                        }
            
            Returns:
                str: Confirmation message
            """
            if scores is None or not scores:
                return "Error: scores parameter is required. Please provide a dictionary mapping source URLs to scores."
            return tracker.submit_scores(scores)

        return Agent(
            model=AzureOpenAI(
                id=self._azure_openai_model_id,
                api_key=api_key,
                azure_endpoint=azure_endpoint,
                api_version="2024-10-21"
            ),
            tools=[submit_relevance_scores],
            markdown=False,
        )
    
    def _build_scoring_prompt(
        self,
        information: List[RelevantInfo],
        team_info_aggregate: TeamInfoAggregate,
    ) -> str:
        results_text = ""
        for i, info in enumerate(information, 1):
            results_text += f"\n### Result {i}\n"
            results_text += f"**Source:** {info.source}\n"
            results_text += f"**Tagline:** {info.tagline}\n"
            results_text += f"**Reason:** {info.relevance_logic.reason}\n"
            results_text += f"**Topics:** {', '.join(info.relevance_logic.relevant_topics)}\n"
        
        topics_text = "\n".join([f"- {topic.name}" for topic in team_info_aggregate.topics])
        
        company_text = ""
        if self._company_info:
            company_text = f"\n### Company: {self._company_info.name}"
            if self._company_info.strategy:
                company_text += f"\nStrategy: {self._company_info.strategy}"
        
        expert_text = ""
        if self._expert_input:
            expert_text = f"\n### Expert Guidelines:\n{self._expert_input.guidelines}"
        
        return f"""You are a relevance scoring expert for competitive intelligence.

Your task is to evaluate each result and assign a relevance score from 0 to 100.

Current date: {datetime.now().strftime("%B %d, %Y")}
Information timeframe: Looking back {self._days_back} days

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

## Results to Score:{results_text}

## Context:
### Strategic Topics:
{topics_text}{company_text}{expert_text}

## Instructions:
CRITICAL: You MUST call submit_relevance_scores exactly once with ALL results.
The function requires a dictionary where each key is the source URL and each value is the score (0-100).

Example of the CORRECT way to call it:
{{
    "scores": {{
        "https://example.com/article1": 85,
        "https://example.com/article2": 45,
        "https://example.com/article3": 92
    }}
}}"""
    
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
        
        tracker = ScoreTracker()
        agent = self._create_scoring_agent(tracker)
        prompt = self._build_scoring_prompt(
            collected_information.information,
            team_info_aggregate,
        )
        
        await agent.arun(input=prompt)
        
        score_map = tracker.scores
        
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
