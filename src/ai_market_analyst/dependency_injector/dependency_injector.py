import os
import dotenv
from dependency_injector import containers, providers

# Load .env before container initialization
dotenv.load_dotenv()

from ai_market_analyst.domain.interfaces.team_info_processor import TeamInfoProcessor
from ai_market_analyst.domain.interfaces.info_aggregator import InfoAggregator
from ai_market_analyst.domain.interfaces.collector import Collector
from ai_market_analyst.domain.interfaces.knowledge_base import KnowledgeBase
from ai_market_analyst.domain.interfaces.dissemination_engine import DisseminationEngine
from ai_market_analyst.info_aggregator.domain.team_info_aggregate_repository import TeamInfoAggregateRepository
from ai_market_analyst.knowledge_base.domain.storage_backend import StorageBackend
from ai_market_analyst.collector.domain.search_client import SearchClient


class Container(containers.DeclarativeContainer):
    config = providers.Configuration()

    # --- Configuration defaults ---
    config.team_info_file_path.from_env("TEAM_INFO_FILE_PATH", default="./data/teams.yml")
    config.team_info_aggregate_file_path.from_env("TEAM_INFO_AGGREGATE_FILE_PATH", default="./data/team_info_aggregate.pkl")
    config.knowledge_base_file_path.from_env("KNOWLEDGE_BASE_FILE_PATH", default="./data/knowledge_base.json")
    config.azure_openai_model_id.from_env("AZURE_OPENAI_MODEL_ID", default="gpt-4o-mini")
    config.max_results_per_query.from_env("MAX_RESULTS_PER_QUERY", as_=int, default=3)

    # --- Team Info Processor ---
    workpath_team_parser = providers.Singleton(
        "ai_market_analyst.team_info_processor.workpath_team_parser.WorkpathTeamParser",
        yaml_file_path=config.team_info_file_path,
    )

    team_info_processor = providers.Singleton(
        "ai_market_analyst.team_info_processor.workpath_team_processor.WorkpathTeamProcessor",
        parser=workpath_team_parser,
    )

    # --- Info Aggregator ---
    team_info_aggregate_repository = providers.Singleton(
        "ai_market_analyst.info_aggregator.implementation.pickle_team_info_aggregate_repository.PickleTeamInfoAggregateRepository",
        file_path=config.team_info_aggregate_file_path,
    )

    info_aggregator = providers.Singleton(
        "ai_market_analyst.info_aggregator.implementation.topic_based_info_aggregator.TopicBasedInfoAggregator",
        team_info_processor=team_info_processor,
        repository=team_info_aggregate_repository,
        azure_openai_model_id=config.azure_openai_model_id,
    )

    # --- Collector ---
    search_client = providers.Singleton(
        "ai_market_analyst.collector.implementation.tavily_search_client.TavilySearchClient",
    )

    query_generator = providers.Singleton(
        "ai_market_analyst.collector.implementation.query_generator.QueryGenerator",
        azure_openai_model_id=config.azure_openai_model_id,
    )

    source_filter = providers.Singleton(
        "ai_market_analyst.collector.implementation.source_filter.SourceFilter",
    )

    relevance_evaluator = providers.Singleton(
        "ai_market_analyst.collector.implementation.relevance_evaluator.RelevanceEvaluator",
        azure_openai_model_id=config.azure_openai_model_id,
    )

    collector = providers.Singleton(
        "ai_market_analyst.collector.implementation.collector_impl.CollectorImpl",
        search_client=search_client,
        query_generator=query_generator,
        source_filter=source_filter,
        relevance_evaluator=relevance_evaluator,
        max_results_per_query=config.max_results_per_query,
    )

    # --- Knowledge Base ---
    storage_backend = providers.Singleton(
        "ai_market_analyst.knowledge_base.implementation.file_storage_backend.FileStorageBackend",
        file_path=config.knowledge_base_file_path,
    )

    deduplicator = providers.Singleton(
        "ai_market_analyst.knowledge_base.implementation.deduplicator.Deduplicator",
    )

    knowledge_base = providers.Singleton(
        "ai_market_analyst.knowledge_base.implementation.knowledge_base_impl.KnowledgeBaseImpl",
        storage_backend=storage_backend,
        deduplicator=deduplicator,
    )

    # --- Dissemination Engine ---
    dissemination_engine = providers.Singleton(
        "ai_market_analyst.dissemination_engine.dissemination_engine.NewsletterDisseminationEngine",
        team_info_processor=team_info_processor,
    )


container = Container()