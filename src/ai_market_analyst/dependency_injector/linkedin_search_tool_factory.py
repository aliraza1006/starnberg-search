"""
Factory for creating LinkedIn search tools.

This factory reads configuration from environment variables and creates
the appropriate implementation. Currently supports Apify, but can be
extended to support other providers.
"""
import os
from typing import Optional

from dependency_injector.wiring import Provide, inject

from ai_market_analyst.collector.domain.linkedin_search_tool_interface import LinkedInSearchToolInterface
from ai_market_analyst.collector.implementation.linkedin.apify_linkedin_search_tool import ApifyLinkedInSearchTool


@inject
def create_linkedin_search_tool(
    days_back: int = Provide["config.collector_number_of_days_back"],
    limit_per_source: Optional[int] = None,
    deep_scrape: Optional[bool] = None,
) -> Optional[LinkedInSearchToolInterface]:
    """
    Create a LinkedIn search tool if enabled.
    
    Reads configuration from environment variables:
    - LINKEDIN_SCRAPING_ENABLED: Enable/disable LinkedIn scraping ("true", "1", "yes")
    - LINKEDIN_MAX_POSTS_PER_SOURCE: Max posts per company (default: 10)
    - LINKEDIN_DEEP_SCRAPE: Enable deep scraping ("true", "1", "yes", default: false)
    - LINKEDIN_PROVIDER: Provider to use ("apify", default: "apify")
    
    Args:
        days_back: Number of days back to search
        limit_per_source: Override for max posts per source
        deep_scrape: Override for deep scrape setting
        
    Returns:
        LinkedInSearchToolInterface implementation, or None if disabled
    """
    enabled = os.getenv("LINKEDIN_SCRAPING_ENABLED", "").lower() in ("1", "true", "yes")
    if not enabled:
        return None

    provider = os.getenv("LINKEDIN_PROVIDER", "apify").lower()
    
    if limit_per_source is None:
        limit_per_source = int(os.getenv("LINKEDIN_MAX_POSTS_PER_SOURCE", "10"))
    
    if deep_scrape is None:
        deep_scrape = os.getenv("LINKEDIN_DEEP_SCRAPE", "false").lower() in ("1", "true", "yes")

    if provider == "apify":
        return ApifyLinkedInSearchTool(
            days_back=days_back,
            limit_per_source=limit_per_source,
            deep_scrape=deep_scrape,
        )
    else:
        raise ValueError(f"Unknown LinkedIn provider: {provider}. Supported: 'apify'")
