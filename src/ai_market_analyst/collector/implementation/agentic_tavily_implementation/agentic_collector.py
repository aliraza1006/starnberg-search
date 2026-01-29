import json
import logging
import os
from datetime import datetime
from typing import List, Optional

from agno.agent import Agent, RunOutput
from agno.models.azure.openai_chat import AzureOpenAI
from agno.tools import tool
from dependency_injector.wiring import Provide, inject

from ai_market_analyst.collector.domain.linkedin_search_tool_interface import (
    LinkedInSearchToolInterface,
)
from ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.relevance_filter_tool import (
    RelevantResultTracker,
)
from ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.relevance_scorer import (
    RelevanceScorer,
)
from ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.tavily_search_tool import (
    TavilySearchTool,
)
from ai_market_analyst.domain.data.collected_information import CollectedInformation
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.domain.data.expert_input import ExpertInput
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.interfaces.collector import Collector

logger = logging.getLogger(__name__)

class AgenticCollector(Collector):
    """
    A collector implementation that uses a single central agent with tools:
    1. tavily_search - Search for news (with built-in filtering and deduplication)
    2. linkedin_search - Search LinkedIn posts from competitor company pages (if enabled)
    3. mark_as_relevant - Mark a result as relevant for competitive intelligence
    """
    
    @inject
    def __init__(
        self,
        azure_openai_model_id: str = Provide["config.azure_openai_model_id"],
        max_results_per_query: int = Provide["config.collector_max_results_per_query"],
        days_back: int = Provide["config.collector_number_of_days_back"],
        relevance_threshold: float = Provide["config.collector_relevance_threshold"],
        expert_input: Optional[ExpertInput] = Provide["expert_input"],
        company_info: Optional[CompanyInfo] = Provide["company_info"],
        linkedin_search_tool: Optional[LinkedInSearchToolInterface] = Provide["linkedin_search_tool"],
    ):
        self._azure_openai_model_id = azure_openai_model_id
        self._max_results_per_query = max_results_per_query
        self._days_back = days_back
        self._relevance_threshold = relevance_threshold
        self._days_back = days_back
        tavily_api_key: str = os.getenv("TAVILY_API_KEY")
        self._tavily_search_tool = TavilySearchTool(api_key=tavily_api_key, days_back=days_back)
        self._expert_input = expert_input
        self._company_info = company_info
        
        # LinkedIn tool is created via factory - handles provider selection and config
        self._linkedin_search_tool: Optional[LinkedInSearchToolInterface] = linkedin_search_tool

    def _create_agent(self, instructions: str, tracker: RelevantResultTracker) -> Agent:
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        
        if not api_key:
            raise ValueError("AZURE_OPENAI_API_KEY is required")
        if not azure_endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT is required")

        @tool
        async def tavily_search(query: str, max_results: int = self._max_results_per_query) -> str:
            """
            Search for news articles about competitors using the Tavily API.
            
            Results are automatically filtered to remove:
            - Blocked domains (social media sites like Twitter, Facebook, LinkedIn, etc.)
            - Duplicate URLs from previous searches in this session
            
            Args:
                query: The search query to execute. Should be specific and target competitor news.
                max_results: Maximum number of results to return (default: {self._max_results_per_query})
                
            Returns:
                JSON string containing filtered search results with title, url, content, and score.
            """
            output = await self._tavily_search_tool.search(query, max_results)
            return json.dumps({
                "results": [r.model_dump() for r in output.results],
                "filtered_count": output.filtered_count,
                "duplicate_count": output.duplicate_count,
            }, indent=2)

        def mark_as_relevant(
            url: str,
            tagline: str,
            relevant_topics: List[str],
            reason: str,
        ) -> str:
            """
            Mark a search result as relevant for competitive intelligence.
            Call this for each result you determine is strategically relevant.
            
            Args:
                url: The article URL
                tagline: A concise summary of the competitor action
                relevant_topics: List of strategic topics this relates to
                reason: Explanation of the competitive implication
                
            Returns:
                Confirmation that the result was marked as relevant
            """
            return tracker.mark_as_relevant(
                url=url,
                tagline=tagline,
                relevant_topics=relevant_topics,
                reason=reason,
            )

        tools = [tavily_search, mark_as_relevant]

        if self._linkedin_search_tool is not None:
            @tool
            async def linkedin_search(company_name: str, max_results: int = 5) -> str:
                """
                Search for recent LinkedIn posts from a competitor company page.
                
                Use this to find announcements, product updates, and news directly from
                competitor LinkedIn pages. This is useful for finding information that
                may not appear in news articles.
                
                Args:
                    company_name: The name of the competitor company (e.g., "Asana", "Monday.com")
                    max_results: Maximum number of posts to return (default: 5)
                    
                Returns:
                    JSON string containing LinkedIn posts with title, url, content, and author.
                """
                output = await self._linkedin_search_tool.search(company_name, max_results)
                return json.dumps({
                    "company_name": output.company_name,
                    "company_url": output.company_url,
                    "results": [r.model_dump() for r in output.results],
                    "error": output.error,
                }, indent=2)
            
            tools.append(linkedin_search)

        return Agent(
            model=AzureOpenAI(
                id=self._azure_openai_model_id,
                api_key=api_key,
                azure_endpoint=azure_endpoint,
                api_version="2024-10-21",
                reasoning_effort="medium",
            ),
            instructions=instructions,
            tools=tools,
            markdown=False,
            reasoning=True,
            reasoning_min_steps=5,
        )

    def _build_system_prompt(self) -> str:
        linkedin_section = ""
        if self._linkedin_search_tool is not None:
            linkedin_section = """
2. **linkedin_search**: Search for recent posts from a competitor's LinkedIn company page. Use this to find announcements and updates directly from competitors."""

        return f"""You are a competitive intelligence collector agent.

Your task is to gather relevant news about competitors based on the strategic topics provided.

You have access to the following tools:
1. **tavily_search**: Search for news articles about competitors. Results are automatically filtered to remove social media sites and duplicate URLs.{linkedin_section}
3. **mark_as_relevant**: Mark a result as relevant (call this for each relevant result)

What to do (do all of this before responding):
- Make a step by step plan for what you are going to do, and mark it off when you are done with each step (do not respond until all items on your list are marked off)
- For each strategic topic, generate 2-3 targeted search queries about competitor activities
- Execute searches using tavily_search (results are already filtered and deduplicated)
- Evaluate and filter each result for competitive intelligence value, and relevance to the strategic topics
- Only for relevant results, call mark_as_relevant with:
   - A concise tagline summarizing the competitor action
   - A reason explaining the competitive implication (threat/opportunity) and why this is considered relevant
   - The relevant topics

RELEVANCE CRITERIA - Only mark as relevant if the article/post contains:
- Pricing changes or new pricing strategies
- Product launches, updates, or discontinuations
- Partnerships, acquisitions, or market expansions
- Funding rounds or financial news
- Leadership changes or organizational restructuring
- Strategic announcements or market positioning
- All of these only if the other companies are competitors to the company of interest

Be thorough but selective. Quality over quantity. The final response is not important, only the calls to mark_as_relevant.
Only respond after you have completed all the steps in the workflow."""

    def _build_user_prompt(
        self,
        team_info_aggregate: TeamInfoAggregate,
        expert_input: Optional[ExpertInput],
        company_info: Optional[CompanyInfo],
    ) -> str:
        current_date = datetime.now().strftime("%B %d, %Y")
        parts = [f"## Strategic Topics to Research (as of {current_date}, looking back {self._days_back} days):"]
        
        for topic in team_info_aggregate.topics:
            team_count = len(team_info_aggregate.teams_by_topic.get(topic.name, []))
            parts.append(f"- {topic.name} ({team_count} teams subscribed)")
        
        if company_info:
            parts.append(f"\n## Company Information:\n{company_info.to_prompt()}")
        
        if expert_input:
            parts.append(f"\n## Expert Guidelines:\n{expert_input.guidelines}")
        
        parts.append("""
# What to do (do all of this before responding):
- Make a step by step plan for what you are going to do, and mark it off when you are done with each step (do not respond until all items on your list are marked off)
- For each strategic topic, generate 2-3 targeted search queries about competitor activities
- Execute searches using tavily_search (results are already filtered and deduplicated)
- Evaluate and filter each result for competitive intelligence value, and relevance to the strategic topics
- Only for relevant results, call mark_as_relevant with:
   - A concise tagline summarizing the competitor action
   - A reason explaining the competitive implication (threat/opportunity) and why this is considered relevant
   - The relevant topics
"""
        )
        
        return "\n".join(parts)

    async def collect(
        self,
        team_info_aggregate: TeamInfoAggregate,
    ) -> CollectedInformation:
        self._tavily_search_tool.clear_seen_urls()
        if self._linkedin_search_tool:
            self._linkedin_search_tool.clear_seen_urls()
        
        tracker = RelevantResultTracker()
        
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(team_info_aggregate, self._expert_input, self._company_info)
        
        agent = self._create_agent(system_prompt, tracker)
        await agent.aprint_response(
            input=user_prompt,
            show_full_reasoning=True,
            show_message=False
        )
        #result: RunOutput = await agent.arun(input=user_prompt)
        #logger.info(result.content)

        collected_information = CollectedInformation(information=tracker.get_relevant_results())
        
        relevance_scorer = RelevanceScorer(
            azure_openai_model_id=self._azure_openai_model_id,
            relevance_threshold=self._relevance_threshold,
            company_info=self._company_info,
            expert_input=self._expert_input,
            days_back=self._days_back,
        )
        
        return await relevance_scorer.score_and_filter(
            collected_information=collected_information,
            team_info_aggregate=team_info_aggregate,
        )
