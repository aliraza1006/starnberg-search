from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional
from dependency_injector.wiring import inject, Provide
from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut
from ai_market_analyst.domain.data.team_newsletter import TeamNewsletter
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.domain.data.team_info_aggregate import TeamInfoAggregate
from ai_market_analyst.domain.interfaces.dissemination_engine import DisseminationEngine
from ai_market_analyst.domain.interfaces.info_aggregator import InfoAggregator
from ai_market_analyst.domain.interfaces.team_info_processor import TeamInfoProcessor
from ai_market_analyst.dissemination_engine.newsletter_writer import NewsletterAgent


class NewsletterDisseminationEngine(DisseminationEngine):
    """
    Disseminates information to teams via personalized newsletters.

    Implements the DisseminationEngine interface from the domain layer.

    Flow:
    1. Get all information to be sent out
    2. Get list of teams from team processor
    3. For each team:
       - Agent receives ALL information and team context
       - Agent decides what's relevant
       - Agent creates and saves email using _write_email tool when relevant
    """

    @inject
    def __init__(
        self,
        team_info_processor: TeamInfoProcessor = Provide["team_info_processor"],
        info_aggregator: InfoAggregator = Provide["info_aggregator"],
        company_info: CompanyInfo = Provide["company_info"],
        emails_dir: Optional[str] = Provide["tenant_config.provided.emails_folder_path"],
    ):
        """
        Initialize the newsletter dissemination engine.

        Args:
            team_info_processor: Provides access to team information
            emails_dir: Optional path for emails directory (string or Path)
        """
        self._team_info_processor = team_info_processor
        if isinstance(emails_dir, Provide):
            emails_dir = None
        emails_path = Path(emails_dir) if emails_dir else None
        self._newsletter_agent = NewsletterAgent(emails_dir=emails_path)
        self._info_aggregator = info_aggregator
        self._company_info = company_info
        if isinstance(self._info_aggregator, Provide):
            self._info_aggregator = None
        if isinstance(self._company_info, Provide):
            self._company_info = None

    def _build_topics_by_team(self, team_info_aggregate: TeamInfoAggregate) -> Dict[str, List[str]]:
        """Invert teams_by_topic to get topics_by_team mapping."""
        topics_by_team: Dict[str, List[str]] = defaultdict(list)
        for topic_name, team_ids in team_info_aggregate.teams_by_topic.items():
            for team_id in team_ids:
                topics_by_team[team_id].append(topic_name)
        return dict(topics_by_team)

    async def disseminate(self, info_to_be_sent_out: InfoToBeSentOut, team_ids_to_disseminate: Optional[List[str]] = None) -> List[TeamNewsletter]:
        """
        Disseminate information to all teams via newsletters.

        Args:
            info_to_be_sent_out: All collected information to disseminate
            team_ids_to_disseminate: Optional list of team IDs to disseminate to

        Returns:
            List of TeamNewsletter objects with the generated content
        """
        all_info = info_to_be_sent_out.information
        teams = await self._team_info_processor.get_info_about_all_teams()
        topics_by_team = None
        if self._info_aggregator is not None:
            team_info_aggregate = await self._info_aggregator.get_team_info_aggregate()
            topics_by_team = self._build_topics_by_team(team_info_aggregate)

        results = []
        for team in teams:
            team_id = str(team.data.get('id', 'unknown'))
            # Skip if team_ids filter is provided and this team isn't in it
            if team_ids_to_disseminate is not None and team_id not in team_ids_to_disseminate:
                continue
            team_topics = team.data.get('topics')
            if team_topics is None and topics_by_team is not None:
                team_topics = topics_by_team.get(team_id)
            if team_topics is None:
                continue
            # Enrich team data with assigned topics
            team.data['topics'] = team_topics
            try:
                if self._company_info is None:
                    results.extend(await self._newsletter_agent.process_team(team, all_info))
                else:
                    results.extend(await self._newsletter_agent.process_team(team, all_info, self._company_info))
            except Exception as e:
                error_message = f"Error processing team {team_id}: {e}"
                print(error_message)

        return results
