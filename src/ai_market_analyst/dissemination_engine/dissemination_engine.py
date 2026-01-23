from ai_market_analyst.domain.data.info_to_be_sent_out import InfoToBeSentOut
from ai_market_analyst.dissemination_engine.newsletter_writer import NewsletterAgent

class DisseminationEngine:
    """
    Orchestrates the newsletter creation process using a reasoning agent.
    
    Flow:
    1. Get all information to be sent out
    2. Get list of teams from team processor
    3. For each team:
       - Agent receives ALL information and team context
       - Agent decides what's relevant
       - Agent creates and saves email using writeemail tool
    """
    
    def __init__(self, info_to_be_sent_out: InfoToBeSentOut, team_processor):
        """
        Initialize the dissemination engine.
        
        Args:
            info_to_be_sent_out: All collected information to disseminate
            team_processor: Provides access to team information
        """
        self.info_to_be_sent_out = info_to_be_sent_out
        self.team_processor = team_processor
        self.newsletter_agent = NewsletterAgent()

    async def dissemination_orchestrator(self):
        """
        Main orchestration method that processes all teams.
        
        For each team:
        - Pass ALL available information
        - Let the agent decide what's relevant
        - Agent creates and saves the email
        """
        # Get all information to be sent out
        all_info = self.info_to_be_sent_out.information
        
        # Get list of teams from team processor using the TeamInfoProcessor interface
        teams = self.team_processor.get_info_about_all_teams()
        
        # Process each team
        results = []
        for team in teams:
            try:
                result = self.newsletter_agent.process_team(team, all_info)
                results.append({
                    'team_id': team.data.get('team_id', 'unknown'),
                    'status': 'success',
                    'message': result
                })
            except Exception as e:
                results.append({
                    'team_id': team.data.get('team_id', 'unknown'),
                    'status': 'error',
                    'message': str(e)
                })
                print(f"Error processing team {team.data.get('team_id', 'unknown')}: {e}")
        
        return results
