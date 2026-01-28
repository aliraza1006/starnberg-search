import logging
from typing import Dict, List

from ai_market_analyst.domain.data.team_info import TeamInfo


class TopicAssignmentTracker:
    def __init__(self, team_id_to_team: Dict[str, TeamInfo]):
        self.team_id_to_team = team_id_to_team
        self.processed_team_ids: set = set()
        self.new_topics: List[str] = []
        self.assignments: Dict[str, List[str]] = {}  # team_id -> list of topic names
    
    def save_topic_assignments(
        self,
        assignments: Dict[str, List[str]],
        new_topics: List[str] = None
    ) -> str:
        """
        Save topic assignments for multiple teams at once.
        
        Args:
            assignments: Dict mapping team_id to list of topic names
            new_topics: Optional list of new topic names being created
        
        Returns:
            Confirmation message
        """
        logging.info(f"Tracker: Available team IDs: {list(self.team_id_to_team.keys())}")
        logging.info(f"Tracker: Received assignment IDs: {list(assignments.keys())}")
        
        invalid_ids = []
        for team_id in assignments.keys():
            if team_id not in self.team_id_to_team:
                invalid_ids.append(team_id)
        
        if invalid_ids:
            return f"Error: Invalid team IDs: {invalid_ids}"
        
        if new_topics:
            for topic in new_topics:
                if topic not in self.new_topics:
                    self.new_topics.append(topic)
        
        for team_id, topic_names in assignments.items():
            self.assignments[team_id] = topic_names
            self.processed_team_ids.add(team_id)
        
        logging.info(f"Tracker: Processed team IDs so far: {self.processed_team_ids}")
        return f"Saved assignments for {len(assignments)} teams"
    
    def get_skipped_team_ids(self) -> List[str]:
        all_team_ids = set(self.team_id_to_team.keys())
        skipped = list(all_team_ids - self.processed_team_ids)
        logging.info(f"Tracker: Skipped team IDs: {skipped} (all={list(all_team_ids)}, processed={list(self.processed_team_ids)})")
        return skipped
