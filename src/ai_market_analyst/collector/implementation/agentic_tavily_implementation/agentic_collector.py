import json
import logging
import os
from typing import Optional, List

from agno.agent import Agent
from agno.models.azure.openai_chat import AzureOpenAI
from agno.tools import tool
from dependency_injector.wiring import Provide, inject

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

logger = logging.getLogger(__name__)


class AgenticCollector(Collector):
    """
    A collector implementation that uses a single central agent with two tools:
    1. tavily_search - Search for news (with built-in filtering and deduplication)
    2. mark_as_relevant - Mark a result as relevant for competitive intelligence
    """
    
    @inject
    def __init__(
        self,
        azure_openai_model_id: str = Provide["config.azure_openai_model_id"],
        max_results_per_query: int = Provide["config.collector_max_results_per_query"],
        days_back: int = Provide["config.collector_number_of_days_back"],
        expert_input: Optional[ExpertInput] = Provide["expert_input"],
        company_info: Optional[CompanyInfo] = Provide["company_info"]
    ):
        self._azure_openai_model_id = azure_openai_model_id
        self._max_results_per_query = max_results_per_query
        self._days_back = days_back
        tavily_api_key: str = os.getenv("TAVILY_API_KEY")
        self._tavily_search_tool = TavilySearchTool(api_key=tavily_api_key, days_back=days_back)
        self._expert_input = expert_input
        self._company_info = company_info
        self._linkedin_enabled = os.getenv("LINKEDIN_SCRAPING_ENABLED", "").lower() in ("1", "true", "yes")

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

Be thorough but selective. Quality over quantity."""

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
            parts.append(f"\n## Company Information:\n{company_info.to_prompt()}")
        
        if expert_input:
            parts.append(f"\n## Expert Guidelines:\n{expert_input.guidelines}")
        
        parts.append("\n## Instructions:")
        parts.append("Search for competitor news related to each topic, filter and evaluate results, and mark relevant ones.")
        
        return "\n".join(parts)

    async def collect(
        self,
        team_info_aggregate: TeamInfoAggregate,
    ) -> CollectedInformation:
        self._tavily_search_tool.clear_seen_urls()
        
        tracker = RelevantResultTracker()
        
        linkedin_results_section = await self._fetch_linkedin_posts_section()
        
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(team_info_aggregate, self._expert_input, self._company_info)
        if linkedin_results_section:
            user_prompt += linkedin_results_section
        
        agent = self._create_agent(system_prompt, tracker)
        await agent.arun(input=user_prompt)
        
        return CollectedInformation(information=tracker.get_relevant_results())

    async def _fetch_linkedin_posts_section(self) -> str:
        if not self._linkedin_enabled:
            return ""

        if not self._expert_input or not self._expert_input.guidelines:
            return ""

        try:
            from ai_market_analyst.collector.linkedin.linkedin_post_collector import (
                LinkedInPostCollector,
                parse_competitor_names_from_guidelines,
            )
            from ai_market_analyst.collector.linkedin.company_url_resolver import LinkedInCompanyUrlResolver
            from ai_market_analyst.collector.linkedin.apify_post_source import ApifyLinkedInPostSource
            from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.tavily_search_client import TavilySearchClient

            competitor_names = parse_competitor_names_from_guidelines(self._expert_input.guidelines)
            if not competitor_names:
                logger.info("No competitor names found in expert guidelines for LinkedIn scraping")
                return ""

            logger.info(f"LinkedIn scraping enabled. Fetching posts for {len(competitor_names)} competitors: {competitor_names}")

            search_client = TavilySearchClient(days_back=30)
            url_resolver = LinkedInCompanyUrlResolver(search_client=search_client)
            post_source = ApifyLinkedInPostSource()

            linkedin_collector = LinkedInPostCollector(
                post_source=post_source,
                url_resolver=url_resolver,
                days_back=self._days_back,
                limit_per_source=int(os.getenv("LINKEDIN_MAX_POSTS_PER_SOURCE", "10")),
                deep_scrape=os.getenv("LINKEDIN_DEEP_SCRAPE", "true").lower() in ("1", "true", "yes"),
            )

            results = await linkedin_collector.collect_for_competitors(competitor_names)

            if not results:
                logger.info("No LinkedIn posts found for competitors")
                return ""

            logger.info(f"Fetched {len(results)} LinkedIn posts from competitors")

            lines = ["\n\n## LinkedIn Posts from Competitors (pre-fetched):"]
            lines.append("Review these posts and mark relevant ones using mark_as_relevant.\n")
            for i, r in enumerate(results, 1):
                lines.append(f"### Post {i}")
                lines.append(f"- **URL**: {r.url}")
                lines.append(f"- **Title**: {r.title}")
                if r.published_date:
                    lines.append(f"- **Date**: {r.published_date}")
                lines.append(f"- **Content**: {r.content[:500]}{'...' if len(r.content) > 500 else ''}")
                lines.append("")

            return "\n".join(lines)

        except Exception as e:
            logger.error(f"Failed to fetch LinkedIn posts: {e}", exc_info=True)
            return ""
