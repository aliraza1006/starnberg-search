# Newsletter Agent with Email Tool
#
# Single reasoning agent that:
# 1. Receives ALL available information and team context
# 2. Decides which information is relevant for the team
# 3. Uses writeemail tool to create and save the newsletter
#
from pathlib import Path
from typing import List
from datetime import datetime
from ai_market_analyst.domain.data.collected_information import RelevantInfo
from ai_market_analyst.domain.data.team_info import TeamInfo
from agno.agent import Agent


class NewsletterAgent:
    """
    Single reasoning agent that decides what information to include
    in team newsletters and uses the writeemail tool to save them.
    """
    
    @staticmethod
    def _writeemail(subject: str, content: str, team_id: str) -> str:
        """
        Tool function that saves an email to a text file.
        
        Args:
            subject: The email subject line
            content: The email body content
            team_id: The team identifier (used for filename)
            
        Returns:
            Success message with file path
        """
        # Create emails directory if it doesn't exist
        emails_dir = Path("emails")
        emails_dir.mkdir(exist_ok=True)
        
        # Create filename with team_id and timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = emails_dir / f"{team_id}_{timestamp}.txt"
        
        # Format the email content
        email_text = f"""Subject: {subject}

{content}
"""
        
        # Write to file
        with open(filename, 'w') as f:
            f.write(email_text)
        
        return f"Email saved successfully to {filename}"
    
    def __init__(self):
        """Initialize the Agno agent with the writeemail tool"""
        self.agent = self._create_agent()
    
    def process_team(self, team: TeamInfo, all_info: List[RelevantInfo]) -> str:
        """
        Process one team: analyze all available info, decide what's relevant,
        and create an email using the writeemail tool.
        
        Args:
            team: The team information (includes topics, interests, etc.)
            all_info: ALL available information to be sent out
            
        Returns:
            Result message from the agent
        """
        # Prepare the prompt for the agent
        prompt = self._prepare_prompt(team, all_info)
        
        # Run the agent (it will decide what to include and call writeemail)
        result = self.agent.run(prompt)
        
        return result.content
    
    def _prepare_prompt(self, team: TeamInfo, all_info: List[RelevantInfo]) -> str:
        """
        Create the prompt that gives the agent team context and all available information.
        
        Args:
            team: Team information
            all_info: All available information items
            
        Returns:
            Formatted prompt string
        """
        # Extract team details
        team_data = team.data
        team_id = team_data.get('team_id', 'unknown')
        team_topics = team_data.get('topics', [])
        team_interests = team_data.get('interests', [])
        
        # Build the prompt
        parts = [
            f"""# Task: Create Newsletter for Team {team_id}
            ## Team Context
            **Team ID**: {team_id}
            **Topics of Interest**: {', '.join(team_topics) if team_topics else 'Not specified'}
            **Team Interests**: {', '.join(team_interests) if team_interests else 'Not specified'}
            ## Available Information
            Below is ALL available information. You must decide which items are relevant for this team.
            """
        ]
        
        # Add all available information
        for idx, info in enumerate(all_info, 1):
            parts.extend([
                f"### Item {idx}",
                f"**Tagline**: {info.tagline}",
                f"**Source**: {info.source}",
                f"**Topics**: {', '.join(info.relevance_logic.relevent_topics)}",
                f"**Reason**: {info.relevance_logic.reason}",
                ""
            ])
        
        parts.extend([
            f"""---
            ## Your Task
            1. Analyze the team's topics and interests
            2. Review ALL available information items
            3. Decide which items are relevant for this team
            4. Create an engaging newsletter with:
                - A compelling subject line
                - Professional and friendly tone
                - Clear explanations of why each item matters to the team
                - Proper formatting and structure
                - Use the writeemail tool to save the newsletter
                - Call writeemail(subject='...', content='...', team_id='{team_id}')"""
        ])
        
        return "\n".join(parts)
    
    def _create_agent(self) -> Agent:
        """
        Create the Agno agent with the writeemail tool.
        
        Returns:
            Configured Agno Agent with email writing capabilities
        """
        return Agent(
            name="Newsletter Agent",
            role="Technical Newsletter Creator",
            instructions="""You are an expert technical newsletter creator. Your job is to:

1. **Analyze Team Context**: Understand the team's topics and interests
2. **Evaluate Relevance**: Review ALL available information and decide what matters to this team
3. **Create Quality Content**: Write engaging, informative newsletters that:
   - Have clear, compelling subject lines
   - Use professional but friendly tone
   - Explain why each piece of information matters to the team
   - Include source links
   - Are well-structured and easy to read
4. **Use the Tool**: Call writeemail with the subject and content you create

Guidelines:
- Only include information that's truly relevant to the team's interests
- If nothing is relevant, create a brief email explaining that
- Keep newsletters concise but informative
- Focus on actionable insights and practical value
- Format content with proper markdown for readability

Remember: You MUST call the writeemail tool to complete your task.""",
            tools=[NewsletterAgent._writeemail],
            markdown=True
        )
