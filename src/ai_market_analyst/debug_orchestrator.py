import dotenv
import logging
from typing import Optional
import asyncio
import json
from dependency_injector.wiring import inject, Provide
from ai_market_analyst.dependency_injector import container, Container
from ai_market_analyst.domain.interfaces.team_info_processor import TeamInfoProcessor
from ai_market_analyst.domain.interfaces.info_aggregator import InfoAggregator
from ai_market_analyst.domain.interfaces.collector import Collector
from ai_market_analyst.domain.interfaces.knowledge_base import KnowledgeBase
from ai_market_analyst.domain.interfaces.dissemination_engine import DisseminationEngine
from ai_market_analyst.domain.data.expert_input import ExpertInput
from ai_market_analyst.domain.data.company_info import CompanyInfo

logger = logging.getLogger(__name__)

class DebugOrchestrator:
    @inject
    def __init__(
        self,
        team_info_processor: TeamInfoProcessor = Provide[Container.team_info_processor],
        info_aggregator: InfoAggregator = Provide[Container.info_aggregator],
        collector: Collector = Provide[Container.collector],
        knowledge_base: KnowledgeBase = Provide[Container.knowledge_base],
        dissemination_engine: DisseminationEngine = Provide[Container.dissemination_engine]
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
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    dotenv.load_dotenv()

    # Create company info with default value
    company_info = CompanyInfo(
        name="Siemens Energy Grid Technology",
        strategy="Leading the energy transition through innovative solutions in power generation, transmission, and distribution"
    )

    # Override container's company_info before wiring
    container.company_info.override(company_info)

    # Wire the container to all ai_market_analyst packages
    # This automatically wires all modules that use @inject decorator
    container.wire(
        modules=[__name__],
        packages=["ai_market_analyst"]
    )

    # Dependencies are automatically injected via the container
    orchestrator = DebugOrchestrator()
    asyncio.run(orchestrator.run(company_info=company_info))