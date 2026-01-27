from pathlib import Path
from typing import List, Optional
from dependency_injector.wiring import inject, Provide
from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut
from ai_market_analyst.domain.data.team_newsletter import TeamNewsletter
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.domain.interfaces.dissemination_engine import DisseminationEngine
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
    def __init__(self, team_info_processor: TeamInfoProcessor = Provide["team_info_processor"], emails_dir: Optional[Path] = None):
        """
        Initialize the newsletter dissemination engine.

        Args:
            team_info_processor: Provides access to team information
            emails_dir: Optional path for emails directory
        """
        self.team_info_processor = team_info_processor
        self.newsletter_agent = NewsletterAgent(emails_dir=emails_dir)

    async def disseminate(self, info_to_be_sent_out: InfoToBeSentOut, company_info: Optional[CompanyInfo] = None) -> List[TeamNewsletter]:
        """
        Disseminate information to all teams via newsletters.

        Args:
            info_to_be_sent_out: All collected information to disseminate
            company_info: Optional company strategy information to include in newsletters

        Returns:
            List of TeamNewsletter objects with the generated content
        """
        all_info = info_to_be_sent_out.information
        teams = await self.team_info_processor.get_info_about_all_teams()

        results = []
        for team in teams:
            if team.data.get('topics') is not None: 
                team_id = team.data.get('team_id', 'unknown')
                try:
                    results.extend(await self.newsletter_agent.process_team(team, all_info, company_info))
                except Exception as e:
                    error_message = f"Error processing team {team_id}: {e}"
                    print(error_message)

        return results
