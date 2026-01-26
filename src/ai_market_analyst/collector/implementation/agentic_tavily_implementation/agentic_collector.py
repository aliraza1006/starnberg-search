import json
import os
from typing import Optional, List

from agno.agent import Agent
from agno.models.azure.openai_chat import AzureOpenAI
from agno.tools import tool

from ai_market_analyst.domain.interfaces.collector import Collector
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.expert_input import ExpertInput
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.domain.data.collected_information import CollectedInformation

from ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.tavily_search_tool import (
    TavilySearchTool,
)
from ai_market_analyst.collector.implementation.agentic_tavily_implementation.tools.relevance_filter_tool import (
    RelevantResultTracker,
)


class AgenticCollector(Collector):
    """
    A collector implementation that uses a single central agent with two tools:
    1. tavily_search - Search for news (with built-in filtering and deduplication)
    2. mark_as_relevant - Mark a result as relevant for competitive intelligence
    """
    
    def __init__(
        self,
        azure_openai_model_id: str = "gpt-4o-mini",
        max_results_per_query: int = 10,
        tavily_api_key: str | None = None,
        days_back: int = 7,
    ):
        self._azure_openai_model_id = azure_openai_model_id
        self._max_results_per_query = max_results_per_query
        self._tavily_search_tool = TavilySearchTool(api_key=tavily_api_key, days_back=days_back)

    def _create_agent(self, instructions: str, tracker: RelevantResultTracker) -> Agent:
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        
        if not api_key:
            raise ValueError("AZURE_OPENAI_API_KEY is required")
        if not azure_endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT is required")

        @tool
        async def tavily_search(query: str, max_results: int = 10) -> str:
            """
            Search for news articles about competitors using the Tavily API.
            
            Results are automatically filtered to remove:
            - Blocked domains (social media sites like Twitter, Facebook, LinkedIn, etc.)
            - Duplicate URLs from previous searches in this session
            
            Args:
                query: The search query to execute. Should be specific and target competitor news.
                max_results: Maximum number of results to return (default: 10)
                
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
            title: str,
            url: str,
            content: str,
            tagline: str,
            reason: str,
            relevant_topics: List[str],
            published_date: str | None = None,
        ) -> str:
            """
            Mark a search result as relevant for competitive intelligence.
            Call this for each result you determine is strategically relevant.
            
            Args:
                title: The article title
                url: The article URL
                content: The article content
                tagline: A concise 1-2 sentence summary focusing on the competitor action
                reason: Explanation of the competitive threat or opportunity
                relevant_topics: List of strategic topics this relates to
                published_date: Optional publication date
                
            Returns:
                Confirmation that the result was marked as relevant
            """
            return tracker.mark_as_relevant(
                title=title,
                url=url,
                content=content,
                tagline=tagline,
                reason=reason,
                relevant_topics=relevant_topics,
                published_date=published_date,
            )

        return Agent(
            model=AzureOpenAI(
                id=self._azure_openai_model_id,
                api_key=api_key,
                azure_endpoint=azure_endpoint,
                api_version="2024-10-21"
            ),
            instructions=instructions,
            tools=[tavily_search, mark_as_relevant],
            markdown=False,
        )

    def _build_system_prompt(self) -> str:
        return f"""You are a competitive intelligence collector agent.

Your task is to gather relevant news about competitors based on the strategic topics provided.

You have access to the following tools:
1. **tavily_search**: Search for news articles about competitors. Results are automatically filtered to remove social media sites and duplicate URLs.
2. **mark_as_relevant**: Mark a result as relevant (call this for each relevant result)

WORKFLOW:
1. For each strategic topic, generate 2-3 targeted search queries about competitor activities
2. Execute searches using tavily_search (results are already filtered and deduplicated)
3. Evaluate each result for competitive intelligence value
4. For relevant results, call mark_as_relevant with:
   - A concise tagline summarizing the competitor action
   - A reason explaining the competitive implication (threat/opportunity)
   - The relevant topics

RELEVANCE CRITERIA - Only mark as relevant if the article contains:
- Pricing changes or new pricing strategies
- Product launches, updates, or discontinuations
- Partnerships, acquisitions, or market expansions
- Funding rounds or financial news
- Leadership changes or organizational restructuring
- Strategic announcements or market positioning

Be thorough but selective. Quality over quantity.
Max results per search: {self._max_results_per_query}"""

    def _build_user_prompt(
        self,
        team_info_aggregate: TeamInfoAggregate,
        expert_input: Optional[ExpertInput],
        company_info: Optional[CompanyInfo],
    ) -> str:
        parts = ["## Strategic Topics to Research:"]
        
        for topic in team_info_aggregate.topics:
            team_count = len(team_info_aggregate.teams_by_topic.get(topic.name, []))
            parts.append(f"- {topic.name} ({team_count} teams subscribed)")
        
        if company_info:
            parts.append(f"\n## Company Strategy Context:\n{company_info.strategy}")
        
        if expert_input:
            parts.append(f"\n## Expert Guidelines:\n{expert_input.guidelines}")
        
        parts.append("\n## Instructions:")
        parts.append("Search for competitor news related to each topic, filter and evaluate results, and mark relevant ones.")
        
        return "\n".join(parts)

    async def collect(
        self,
        team_info_aggregate: TeamInfoAggregate,
        expert_input: Optional[ExpertInput] = None,
        company_info: Optional[CompanyInfo] = None,
    ) -> CollectedInformation:
        self._tavily_search_tool.clear_seen_urls()
        
        tracker = RelevantResultTracker()
        
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(team_info_aggregate, expert_input, company_info)
        
        agent = self._create_agent(system_prompt, tracker)
        await agent.arun(input=user_prompt)
        
        return CollectedInformation(information=tracker.get_relevant_results())
