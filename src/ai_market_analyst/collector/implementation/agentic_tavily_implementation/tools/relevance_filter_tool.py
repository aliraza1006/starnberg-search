from typing import List
import logging

from pydantic import BaseModel, Field

from ai_market_analyst.domain.data.collected_information import RelevantInfo, RelevanceLogic


class RelevantResultTracker:
    """
    Tracker for relevant results marked by the agent.
    
    Similar to TopicAssignmentTracker, this class tracks results that the agent
    marks as relevant via the mark_as_relevant tool, allowing them to be retrieved
    at the end of the collection process.
    """
    
    def __init__(self):
        self._relevant_results: List[RelevantInfo] = []
        self._marked_urls: set = set()
    
    def mark_as_relevant(
        self,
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
        
        Args:
            title: The article title
            url: The article URL
            content: The article content
            tagline: A concise 1-2 sentence summary focusing on the competitor action
            reason: Explanation of the competitive threat or opportunity
            relevant_topics: List of strategic topics this relates to
            published_date: Optional publication date
            
        Returns:
            Confirmation message
        """
        if url in self._marked_urls:
            logging.info(f"RelevantResultTracker: URL already marked: {url}")
            return f"URL already marked as relevant: {url}"
        
        self._marked_urls.add(url)
        
        relevant_info = RelevantInfo(
            tagline=tagline,
            source=url,
            relevance_logic=RelevanceLogic(
                reason=reason,
                relevent_topics=relevant_topics,
            ),
        )
        
        self._relevant_results.append(relevant_info)
        
        logging.info(f"RelevantResultTracker: Marked as relevant: {title} ({url})")
        return f"Marked as relevant: {title}"
    
    def get_relevant_results(self) -> List[RelevantInfo]:
        """
        Get all results that have been marked as relevant.
        
        Returns:
            List of RelevantInfo objects
        """
        return self._relevant_results.copy()
    
    def get_marked_count(self) -> int:
        """
        Get the count of results marked as relevant.
        
        Returns:
            Number of marked results
        """
        return len(self._relevant_results)
    
    def clear(self) -> None:
        """Clear all tracked results."""
        self._relevant_results.clear()
        self._marked_urls.clear()
