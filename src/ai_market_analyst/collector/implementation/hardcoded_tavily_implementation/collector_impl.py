import asyncio
from typing import Optional, Set
from dependency_injector.wiring import inject, Provide

from ai_market_analyst.domain.interfaces.collector import Collector
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.expert_input import ExpertInput
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.domain.data.collected_information import CollectedInformation, RelevantInfo

from ai_market_analyst.collector.domain.search_client import SearchClient
from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.query_generator import QueryGenerator
from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.source_filter import SourceFilter
from ai_market_analyst.collector.implementation.hardcoded_tavily_implementation.relevance_evaluator import RelevanceEvaluator


class CollectorImpl(Collector):
    @inject
    def __init__(
        self,
        search_client: SearchClient = Provide["search_client"],
        query_generator: QueryGenerator = Provide["query_generator"],
        source_filter: SourceFilter = Provide["source_filter"],
        relevance_evaluator: RelevanceEvaluator = Provide["relevance_evaluator"],
        max_results_per_query: int = Provide["config.max_results_per_query"],
        expert_input: Optional[ExpertInput] = Provide["expert_input"],
        company_info: Optional[CompanyInfo] = Provide["company_info"]
    ):
        self._search_client = search_client
        self._query_generator = query_generator
        self._source_filter = source_filter
        self._relevance_evaluator = relevance_evaluator
        self._max_results_per_query = max_results_per_query
        self._expert_input = expert_input
        self._company_info = company_info

    async def collect(
        self,
        team_info_aggregate: TeamInfoAggregate,
    ) -> CollectedInformation:
        all_relevant_info: list[RelevantInfo] = []
        seen_urls: Set[str] = set()

        for topic in team_info_aggregate.topics:
            queries = await self._query_generator.generate_queries(
                topic=topic,
                company_info=self._company_info,
                expert_input=self._expert_input,
            )

            for query in queries:
                search_results = await self._search_client.search(
                    query=query,
                    max_results=self._max_results_per_query,
                )

                filtered_results = self._source_filter.filter(search_results)

                for result in filtered_results:
                    if result.url in seen_urls:
                        continue
                    seen_urls.add(result.url)

                    relevant_info = await self._relevance_evaluator.evaluate(
                        result=result,
                        topic=topic,
                        company_info=self._company_info,
                        expert_input=self._expert_input,
                    )

                    if relevant_info:
                        all_relevant_info.append(relevant_info)

        return CollectedInformation(information=all_relevant_info)
