from typing import List
from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut
from ai_market_analyst.domain.data.team_newsletter import TeamNewsletter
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

    def __init__(self, team_processor: TeamInfoProcessor):
        """
        Initialize the newsletter dissemination engine.

        Args:
            team_processor: Provides access to team information
        """
        self.team_processor = team_processor
        self.newsletter_agent = NewsletterAgent()

    async def disseminate(self, info_to_be_sent_out: InfoToBeSentOut) -> List[TeamNewsletter]:
        """
        Disseminate information to all teams via newsletters.

        Args:
            info_to_be_sent_out: All collected information to disseminate

        Returns:
            List of TeamNewsletter objects with the generated content
        """
        all_info = info_to_be_sent_out.information
        teams = self.team_processor.get_info_about_all_teams()

        results = []
        for team in teams:
            team_id = team.data.get('team_id', 'unknown')
            try:
                result = self.newsletter_agent.process_team(team, all_info)
                results.append(TeamNewsletter(
                    team_id=team_id,
                    relevant_info=all_info,
                    final_content=result
                ))
            except Exception as e:
                error_message = f"Error processing team {team_id}: {e}"
                print(error_message)
                results.append(TeamNewsletter(
                    team_id=team_id,
                    relevant_info=[],
                    final_content=error_message
                ))

        return results
