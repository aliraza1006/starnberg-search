import dotenv
import logging
from typing import Optional
import asyncio
import json
import os
from ai_market_analyst.collector import TavilySearchClient
from ai_market_analyst.domain.interfaces.team_info_processor import TeamInfoProcessor
from ai_market_analyst.domain.interfaces.info_aggregator import InfoAggregator
from ai_market_analyst.domain.interfaces.collector import Collector
from ai_market_analyst.domain.interfaces.knowledge_base import KnowledgeBase
from ai_market_analyst.domain.interfaces.dissemination_engine import DisseminationEngine
from ai_market_analyst.domain.data.expert_input import ExpertInput
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.team_info_processor.workpath_team_parser import WorkpathTeamParser
from ai_market_analyst.team_info_processor.workpath_team_processor import WorkpathTeamProcessor
from ai_market_analyst.info_aggregator import TopicBasedInfoAggregator
from ai_market_analyst.collector import CollectorImpl
from ai_market_analyst.knowledge_base.knowledge_base_impl import KnowledgeBaseImpl
from ai_market_analyst.dissemination_engine.dissemination_engine import NewsletterDisseminationEngine
from ai_market_analyst.info_aggregator import PickleTeamInfoAggregateRepository
from ai_market_analyst.collector import QueryGenerator
from ai_market_analyst.collector import SourceFilter
from ai_market_analyst.collector import RelevanceEvaluator
from ai_market_analyst.knowledge_base.storage_backend import FileStorageBackend
from ai_market_analyst.knowledge_base.deduplicator import Deduplicator

logger = logging.getLogger(__name__)

class DebugOrchestrator:
    def __init__(
        self,
        team_info_processor: TeamInfoProcessor,
        info_aggregator: InfoAggregator,
        collector: Collector,
        knowledge_base: KnowledgeBase,
        dissemination_engine: DisseminationEngine
    ):
        self.team_info_processor = team_info_processor
        self.info_aggregator = info_aggregator
        self.collector = collector
        self.knowledge_base = knowledge_base
        self.dissemination_engine = dissemination_engine

    async def run(
        self,
        expert_input: Optional[ExpertInput] = None,
        company_info: Optional[CompanyInfo] = None
    ):
        logger.info("=" * 80)
        logger.info("Starting Market Analyst Orchestration Pipeline")
        logger.info("=" * 80)
        
        if False:
            logger.info("Skipping pipeline steps for debugging")

        logger.info("\n[STEP 1/5] Processing Team Information...")
        team_info_list = await self.team_info_processor.get_info_about_all_teams()
        logger.info(f"✓ Retrieved information for {len(team_info_list)} teams")
        for idx, team_info in enumerate(team_info_list, 1):
            logger.info(f"  Team {idx}: {team_info}")
        
        input("\n⏸️  Press Enter to continue to Step 2 (Info Aggregation)...")
        
        logger.info("\n[STEP 2/5] Aggregating Team Information...")
        team_info_aggregate = await self.info_aggregator.get_team_info_aggregate()
        logger.info(f"✓ Team info aggregate created:")
        logger.info(f"  {team_info_aggregate}")
        
        input("\n⏸️  Press Enter to continue to Step 3 (Information Collection)...")
        
        logger.info("\n[STEP 3/5] Collecting Market Information...")
        logger.info(f"  Using team aggregate: {team_info_aggregate}")
        logger.info(f"  Expert input: {expert_input}")
        logger.info(f"  Company info: {company_info}")
        collected_information = await self.collector.collect(
            team_info_aggregate=team_info_aggregate,
            expert_input=expert_input,
            company_info=company_info
        )
        logger.info(f"✓ Information collected:")
        logger.info(f"  {collected_information}")
        
        input("\n⏸️  Press Enter to continue to Step 4 (Knowledge Base Storage & Retrieval)...")
        
        logger.info("\n[STEP 4/5] Storing and Retrieving from Knowledge Base...")
        logger.info("  4a. Adding collected information to knowledge base...")
        await self.knowledge_base.add_information(collected_information)
        logger.info("  ✓ Information stored in knowledge base")
            
        logger.info("  4b. Retrieving information to be sent out...")
        info_to_be_sent_out = await self.knowledge_base.get_info_to_be_sent_out()
        logger.info(f"  ✓ Retrieved info to be sent out:")
        logger.info(f"    {info_to_be_sent_out}")
        
        input("\n⏸️  Press Enter to continue to Step 5 (Dissemination)...")
        
        logger.info("\n[STEP 5/5] Disseminating Information...")
        newsletter = await self.dissemination_engine.disseminate(info_to_be_sent_out)
        logger.info("✓ Information successfully disseminated")
        logger.info(f"  Newsletter: {json.dumps([newsletter.model_dump() for newsletter in newsletter], indent=2)}")
        
        logger.info("\n" + "=" * 80)
        logger.info("✅ Pipeline Completed Successfully!")
        logger.info("=" * 80)

if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    dotenv.load_dotenv()

    parser = WorkpathTeamParser(os.getenv("TEAM_INFO_FILE_PATH", "./data/teams.yml"))
    team_info_processor=WorkpathTeamProcessor(parser=parser)
    team_info_aggregate_repository=PickleTeamInfoAggregateRepository("./data/team_info_aggregate.pkl")

    orchestrator = DebugOrchestrator(
        team_info_processor=team_info_processor,
        info_aggregator=TopicBasedInfoAggregator(
            team_info_processor=team_info_processor,
            repository=team_info_aggregate_repository,
            azure_openai_model_id="gpt-5.1"
        ),
        collector=CollectorImpl(
            search_client=TavilySearchClient(),
            query_generator=QueryGenerator(
                azure_openai_model_id="gpt-5.1"
            ),
            source_filter=SourceFilter(),
            relevance_evaluator=RelevanceEvaluator(
                azure_openai_model_id="gpt-5.1"
            ),
            max_results_per_query=3
        ),
        knowledge_base=KnowledgeBaseImpl(
            storage_backend=FileStorageBackend(),
            deduplicator=Deduplicator()
        ),
        dissemination_engine=NewsletterDisseminationEngine(
            team_info_processor=team_info_processor
        )
    )
    asyncio.run(orchestrator.run())