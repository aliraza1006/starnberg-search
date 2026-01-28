import logging
from typing import List

from ai_market_analyst.domain.data.collected_information import RelevanceLogic, RelevantInfo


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
        url: str,
        tagline: str,
        relevant_topics: List[str],
        reason: str,
    ) -> str:
        """
        Mark a search result as relevant for competitive intelligence.
        
        Args:
            url: The article URL (source)
            tagline: A concise summary of the competitor action
            relevant_topics: List of strategic topics this relates to
            reason: Explanation of the competitive implication
            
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
                relevant_topics=relevant_topics,
            ),
        )
        
        self._relevant_results.append(relevant_info)
        
        logging.info(f"RelevantResultTracker: Marked as relevant: {url}")
        return f"Marked as relevant: {url}"
    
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
