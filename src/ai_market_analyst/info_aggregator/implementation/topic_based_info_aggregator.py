from agno.agent import Agent, RunOutput
from agno.models.azure.openai_chat import AzureOpenAI
from agno.tools import tool
from typing import List, Dict, Callable, Optional, Annotated
import json
import logging

from ai_market_analyst.domain.interfaces.info_aggregator import InfoAggregator
from ai_market_analyst.domain.interfaces.team_info_processor import TeamInfoProcessor
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.domain.data.topic import Topic
from ai_market_analyst.info_aggregator.domain.team_info_aggregate_repository import TeamInfoAggregateRepository
from ai_market_analyst.info_aggregator.domain.internal_storage import InternalTeamInfoAggregate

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


class TopicBasedInfoAggregator(InfoAggregator):
    DEFAULT_MAX_BATCH_SIZE = 50
    DEFAULT_MAX_CONTEXT_TOKENS = 100000
    CHARS_PER_TOKEN_ESTIMATE = 4
    
    def __init__(
        self,
        team_info_processor: TeamInfoProcessor,
        repository: TeamInfoAggregateRepository,
        azure_openai_model_id: str = "gpt-4o-mini",
        max_batch_size: int = DEFAULT_MAX_BATCH_SIZE,
        max_context_tokens: int = DEFAULT_MAX_CONTEXT_TOKENS,
        agent_factory: Optional[Callable[[str, list], Agent]] = None
    ):
        self.team_info_processor = team_info_processor
        self.repository = repository
        self.azure_openai_model_id = azure_openai_model_id
        self.max_batch_size = max_batch_size
        self.max_context_tokens = max_context_tokens
        self.agent_factory = agent_factory or self._default_agent_factory
    
    def _default_agent_factory(self, model_id: str, tools: list) -> Agent:
        return Agent(
            model=AzureOpenAI(id=model_id),
            tools=tools,
            markdown=True
        )
        
    async def get_team_info_aggregate(self) -> TeamInfoAggregate:
        try:
            internal_aggregate = await self.repository.load()
        except (FileNotFoundError, Exception):
            internal_aggregate = InternalTeamInfoAggregate(topics=[], teams_by_topic={})
        
        teams = await self.team_info_processor.get_info_about_all_teams()
        
        processed_teams = self._get_processed_teams(internal_aggregate)
        teams_to_process = [team for team in teams if not self._is_team_processed(team, processed_teams)]
        
        if not teams_to_process:
            return internal_aggregate.to_info_aggregate()
        
        updated_internal_aggregate = await self._process_all_teams_in_batches(
            teams_to_process, 
            internal_aggregate
        )
        
        await self.repository.save(updated_internal_aggregate)
        
        return updated_internal_aggregate.to_info_aggregate()
    
    def _get_processed_teams(self, aggregate: InternalTeamInfoAggregate) -> List[TeamInfo]:
        processed = []
        for team_list in aggregate.teams_by_topic.values():
            processed.extend(team_list)
        return processed
    
    def _is_team_processed(self, team: TeamInfo, processed_teams: List[TeamInfo]) -> bool:
        return team in processed_teams
    
    async def _process_all_teams_in_batches(
        self,
        teams_to_process: List[TeamInfo],
        existing_aggregate: InternalTeamInfoAggregate
    ) -> InternalTeamInfoAggregate:
        current_aggregate = existing_aggregate
        remaining_teams = teams_to_process.copy()

        logging.info(f"Processing {len(remaining_teams)} teams in batches")
        
        while remaining_teams:
            batch = self._create_dynamic_batch(remaining_teams, current_aggregate)
            remaining_teams = remaining_teams[len(batch):]
            
            logging.info(f"Processing batch of {len(batch)} teams")
            
            current_aggregate, skipped_teams = await self._process_batch_with_agent(
                batch,
                current_aggregate
            )
            
            if skipped_teams:
                remaining_teams = skipped_teams + remaining_teams
                logging.info(f"Skipped {len(skipped_teams)} teams, continuing with {len(remaining_teams)} remaining")
        
        return current_aggregate
    
    def _create_dynamic_batch(
        self, 
        remaining_teams: List[TeamInfo],
        existing_aggregate: InternalTeamInfoAggregate
    ) -> List[TeamInfo]:
        """
        Create a batch of teams that fits within context window constraints.
        """
        if not remaining_teams:
            return []
        
        base_prompt_tokens = self._estimate_base_prompt_tokens(existing_aggregate)
        available_tokens = self.max_context_tokens - base_prompt_tokens
        
        batch = []
        current_tokens = 0
        
        for team in remaining_teams[:self.max_batch_size]:
            team_tokens = self._estimate_team_tokens(team)
            if current_tokens + team_tokens > available_tokens and batch:
                break
            batch.append(team)
            current_tokens += team_tokens
        
        return batch if batch else [remaining_teams[0]]
    
    def _estimate_base_prompt_tokens(self, aggregate: InternalTeamInfoAggregate) -> int:
        topics_str = ", ".join([topic.name for topic in aggregate.topics])
        base_prompt = f"""You are analyzing teams to assign relevant topics of interest for competitive intelligence.

Existing topics: {topics_str if topics_str else "None"}

Teams to analyze:

For each team, determine the most relevant topic(s) that would help track competitors and market trends."""
        return len(base_prompt) // self.CHARS_PER_TOKEN_ESTIMATE
    
    def _estimate_team_tokens(self, team: TeamInfo) -> int:
        team_str = json.dumps(team.model_dump())
        return len(team_str) // self.CHARS_PER_TOKEN_ESTIMATE
    
    async def _process_batch_with_agent(
        self, 
        batch: List[TeamInfo],
        existing_aggregate: InternalTeamInfoAggregate
    ) -> tuple[InternalTeamInfoAggregate, List[TeamInfo]]:
        team_id_to_team = {str(team.data.get("id", "")): team for team in batch}
        logging.info(f"Batch team IDs: {list(team_id_to_team.keys())}")
        tracker = TopicAssignmentTracker(team_id_to_team)
        
        def save_topic_assignments(
            assignments: Optional[Dict[str, List[str]]] = None,
            new_topics: Optional[List[str]] = None
        ) -> str:
            """
            Save topic assignments for multiple teams at once.
            
            This function must be called with the 'assignments' parameter as a dictionary where each key 
            is a team_id and each value is a list of topic names for that team.
            
            Args:
                assignments: A dictionary mapping team_id (string) to a list of topic names (list of strings).
                            Optional. Can be omitted if only creating new topics.
                            Example: {"7912": ["Power Grid", "Infrastructure"], "7913": ["Procurement"]}
                new_topics: Optional list of strings containing new topic names that don't exist yet.
                           Example: ["Power Grid", "Infrastructure"] if these are new topics.
            
            Example usage:
                save_topic_assignments(
                    assignments={
                        "7912": ["Power Grid Solutions", "Project Management"],
                        "7913": ["Procurement", "Europe & Africa"]
                    },
                    new_topics=["Power Grid Solutions"]
                )
            
            Returns:
                str: Confirmation message about how many teams were processed
            """
            if assignments is None:
                assignments = {}
            
            logging.info(f"Got arguments: assignments={assignments}, new_topics={new_topics}")
            return tracker.save_topic_assignments(assignments, new_topics)
        
        agent = self.agent_factory(self.azure_openai_model_id, [save_topic_assignments])
        
        existing_topics_str = ", ".join([topic.name for topic in existing_aggregate.topics])
        teams_description = self._format_teams_for_agent(batch)
        
        prompt = f"""You are analyzing teams to assign relevant topics of interest for competitive intelligence.

Existing topics: {existing_topics_str if existing_topics_str else "None"}

Teams to analyze:
{teams_description}

For each team, determine the most relevant topic(s) of interest for building a competitor intelligence newsletter. 
If the team wouldn't be interested in competitor intelligence, return an empty list.
You can either:
1. Use existing topics if they match
2. Create new topics if needed (pass them in the new_topics parameter)

CRITICAL: You MUST call save_topic_assignments exactly once with ALL teams in a single call.
The function requires a single dictionary parameter called 'assignments' where:
- Each key is a team ID (the "id" field from the team data)
- Each value is a list of topic names

Example of the CORRECT way to call it:
save_topic_assignments(
    assignments={{
        "7912": ["Power Grid Solutions", "Project Management"],
        "7913": ["Procurement", "Infrastructure"]
    }},
    new_topics=["Power Grid Solutions"]
)

Do NOT call it multiple times or with separate parameters for each team.
Focus on topics that would be useful for finding relevant competitors and market information.
"""
        
        answer: RunOutput = await agent.arun(prompt)
        logging.info(f"Agent answer: {answer.content}")

        updated_aggregate = self._merge_tracker_with_aggregate(
            existing_aggregate,
            tracker
        )
        
        skipped_team_ids = tracker.get_skipped_team_ids()
        skipped_teams = [team_id_to_team[tid] for tid in skipped_team_ids if tid in team_id_to_team]
        
        return updated_aggregate, skipped_teams
    
    def _format_teams_for_agent(self, teams: List[TeamInfo]) -> str:
        lines = []
        for team in teams:
            team_data = json.dumps(team.model_dump(), indent=2)
            lines.append(f"{team_data}\n")
        return "\n".join(lines)
    
    def _merge_tracker_with_aggregate(
        self,
        existing_aggregate: InternalTeamInfoAggregate,
        tracker: TopicAssignmentTracker
    ) -> InternalTeamInfoAggregate:
        all_topics = {topic.name: topic for topic in existing_aggregate.topics}
        
        for new_topic_name in tracker.new_topics:
            if new_topic_name not in all_topics:
                all_topics[new_topic_name] = Topic(name=new_topic_name)
        
        teams_by_topic: Dict[str, List[TeamInfo]] = {
            k: list(v) for k, v in existing_aggregate.teams_by_topic.items()
        }
        
        for topic_name in all_topics.keys():
            if topic_name not in teams_by_topic:
                teams_by_topic[topic_name] = []
        
        for team_id, topic_names in tracker.assignments.items():
            team = tracker.team_id_to_team.get(team_id)
            if not team:
                continue
            
            for topic_name in topic_names:
                if topic_name in all_topics:
                    if team not in teams_by_topic[topic_name]:
                        teams_by_topic[topic_name].append(team)
        
        return InternalTeamInfoAggregate(
            topics=list(all_topics.values()),
            teams_by_topic=teams_by_topic
        )
