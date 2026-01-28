from dependency_injector.wiring import Provide
import logging
import dotenv
from time import sleep

dotenv.load_dotenv()

from ai_market_analyst.domain.interfaces import TeamInfoProcessor, InfoAggregator, Collector, KnowledgeBase, DisseminationEngine

async def run_in_process(
    interactive: bool = False,
    tenant_id: str = Provide["tenant_config.provided.tenant_id"],
    team_info_processor: TeamInfoProcessor = Provide["team_info_processor"],
    info_aggregator: InfoAggregator = Provide["info_aggregator"],
    collector: Collector = Provide["collector"],
    knowledge_base: KnowledgeBase = Provide["knowledge_base"],
    dissemination_engine: DisseminationEngine = Provide["dissemination_engine"],
):
    logging.basicConfig(
        level=logging.INFO,
        format=f'%(asctime)s - [{tenant_id}] - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 80)
    logger.info(f"Starting Market Analyst Pipeline for Tenant: {tenant_id}")
    logger.info("=" * 80)
    
    logger.info(f"\n[STEP 1/5] Processing Team Information...")
    team_info_list = await team_info_processor.get_info_about_all_teams()
    logger.info(f"✓ Retrieved information for {len(team_info_list)} teams")
    
    if interactive:
        input("\n⏸️  Press Enter to continue to Step 2 (Info Aggregation)...")
    else:
        logger.info("\nPaused for 2 seconds to continue to Step 2 (Info Aggregation)...")
        sleep(2)
    
    logger.info(f"\n[STEP 2/5] Aggregating Team Information...")
    team_info_aggregate = await info_aggregator.get_team_info_aggregate()
    logger.info(f"✓ Team info aggregate created")
    
    if interactive:
        input("\n⏸️  Press Enter to continue to Step 3 (Information Collection)...")
    else:
        logger.info("\nPaused for 2 seconds to continue to Step 3 (Information Collection)...")
        sleep(2)
    
    logger.info(f"\n[STEP 3/5] Collecting Market Information...")
    collected_information = await collector.collect(
        team_info_aggregate=team_info_aggregate,
        expert_input=None,
        company_info=None
    )
    logger.info(f"✓ Information collected: {len(collected_information.information)} items")
    
    if interactive:
        input("\n⏸️  Press Enter to continue to Step 4 (Knowledge Base Storage)...")
    else:
        logger.info("\nPaused for 2 seconds to continue to Step 4 (Knowledge Base Storage)...")
        sleep(2)
    
    logger.info(f"\n[STEP 4/5] Storing and Retrieving from Knowledge Base...")
    await knowledge_base.add_information(collected_information)
    info_to_be_sent_out = await knowledge_base.get_info_to_be_sent_out()
    logger.info(f"✓ Retrieved {len(info_to_be_sent_out.information)} items to disseminate")
    
    if interactive:
        input("\n⏸️  Press Enter to continue to Step 5 (Dissemination)...")
    else:
        logger.info("\nPaused for 2 seconds to continue to Step 5 (Dissemination)...")
        sleep(2)
    
    logger.info(f"\n[STEP 5/5] Disseminating Information...")
    newsletters = await dissemination_engine.disseminate(info_to_be_sent_out)
    logger.info(f"✓ Generated {len(newsletters)} newsletters")
    
    logger.info("\n" + "=" * 80)
    logger.info(f"✅ Pipeline Completed Successfully for Tenant: {tenant_id}")
    logger.info("=" * 80)
    
    return newsletters