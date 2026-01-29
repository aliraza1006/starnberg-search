# Newsletter Agent with Email Tool
#
# Single reasoning agent that:
# 1. Receives ALL available information and team context
# 2. Decides which information is relevant for the team
# 3. Uses _write_email tool to create and save the newsletter when relevant
#
import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from agno.agent import Agent
from agno.models.azure.openai_chat import AzureOpenAI

from ai_market_analyst.domain.data.collected_information import RelevantInfo
from ai_market_analyst.domain.data.company_info import CompanyInfo
from ai_market_analyst.domain.data.team_info import TeamInfo
from ai_market_analyst.domain.data.team_newsletter import TeamNewsletter


class NewsletterAgent:
    """
    Single reasoning agent that decides what information to include
    in team newsletters and uses the _write_email tool to save them when relevant.
    """
    
    def __init__(self, emails_dir: Optional[Path] = None):
        """Initialize the Agno agent with the _write_email tool
        
        Args:
            emails_dir: Optional path for emails directory. Defaults to EMAILS_FOLDER_PATH env var.
        """
        self._emails_dir = emails_dir
    
    async def process_team(self, team: TeamInfo, all_info: List[RelevantInfo], company_info: Optional[CompanyInfo] = None) -> List[TeamNewsletter]:
        """
        Process one team: analyze all available info, decide what's relevant,
        and create an email using the _write_email tool when relevant.
        
        Args:
            team: The team information (includes topics, interests, etc.)
            all_info: ALL available information to be sent out
            company_info: Optional company strategy information
            
        Returns:
            List of newsletters sent out
        """

        sent_out_emails: List[TeamNewsletter] = []

        async def _write_email(subject: str, content: str) -> str:
            """
            Tool function that saves an email to a text file.
            
            Args:
                subject: The email subject line
                content: The email body content
                
            Returns:
                Success message with file path
            """
            await self._send_out_email(subject, content, team.get_id())
            sent_out_emails.append(TeamNewsletter(
                team_id=team.get_id(),
                relevant_info=all_info,
                final_content=f"Subject: {subject}\n\n{content}"
            ))
            
            return "Email sent successfully"

        # Prepare the prompt for the agent
        prompt = await self._prepare_prompt(team, all_info, company_info)

        # Run the agent (it will decide what to include and call _write_email when relevant)
        agent = await self._create_agent([_write_email])
        await agent.arun(prompt)
        
        return sent_out_emails
    
    async def _send_out_email(self, subject: str, content: str, team_id: str):
        emails_dir = self._emails_dir or Path(os.getenv("EMAILS_FOLDER_PATH", "./data/emails.txt"))
        emails_dir.mkdir(exist_ok=True)
        
        # Create filename with team_id and timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = emails_dir / f"{team_id}_{timestamp}.txt"

        # Format the email content
        email_text = f"""Subject: {subject}

{content}
"""
        
        # Write to file
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(email_text)

    async def _prepare_prompt(self, team: TeamInfo, all_info: List[RelevantInfo], company_info: Optional[CompanyInfo] = None) -> str:
        """
        Create the prompt that gives the agent team context and all available information.
        
        Args:
            team: Team information
            all_info: All available information items
            company_info: Optional company strategy information
            
        Returns:
            Formatted prompt string
        """
        # Extract team details
        team_data = team.data
        team_topics = team_data.get('topics', [])
        
        # Build company info string
        company_info_str = company_info.to_prompt() if company_info else "Not provided"
        
        # Build the prompt
        parts = [
            f"""# Task: Create Newsletter for Team
            ## Team Context
            **Topics of Interest**: {', '.join(team_topics) if team_topics else 'Not specified'}
            **Team Data**: {json.dumps(team_data)}
            
            ## Company Information
            {company_info_str}
            
            ## Available Information
            Below is ALL available information. You must decide which items are relevant for this team.
            """
        ]
        
        # Add all available information
        for idx, info in enumerate(all_info, 1):
            parts.extend([
                f"""### Item {idx}
                **Tagline**: {info.tagline} 
                **Source**: {info.source}
                **Topics**: {', '.join(info.relevance_logic.relevant_topics)}
                **Reason**: {info.relevance_logic.reason}
                """
            ])
        
        parts.extend([
            """---
            ## Your Task
            1. Analyze the team's topics and interests
            2. Review ALL available information items
            3. Decide which items are relevant for this team
            4. Create an engaging newsletter with:
                - A compelling subject line
                - Professional and friendly tone
                - Clear explanations of why each item matters to the team
                - Proper formatting and structure
                - Only call _write_email if at least one item is relevant
                - Call _write_email(subject='...', content='...') when relevant
                - If nothing is relevant, do NOT call _write_email; reply with a brief note"""
        ])
        
        return "\n".join(parts)
    
    async def _create_agent(self, tools: list) -> Agent:
        """
        Create the Agno agent with the _write_email tool.
        
        Returns:
            Configured Agno Agent with email writing capabilities
        """
        return Agent(
            model=AzureOpenAI(id=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-5-mini")),
            name="Newsletter Agent",
            role="Technical Newsletter Creator",
            instructions="""You are an expert technical newsletter creator. Your job is to:

1. **Analyze Team Context**: Understand the team's topics and interests
2. **Evaluate Relevance**: Review ALL available information and decide which and if any news items matter to this team
3. **Relevance Gate**: If there is no relevant content, do not write any newsletter.
4. **Create Quality Content**: IF and only if there is relevant content, write engaging, informative newsletters that:
   - Have clear, compelling subject lines
   - Use professional but friendly tone
   - Explain why each piece of information matters to the team
   - Include source links
   - Are well-structured and easy to read
5. **Use the Tool**: Call _write_email with the subject and content you create when there is at least one relevant item. Do not call it, if there is nothing relevant for this team.

Guidelines:
- Only include information that's truly relevant to the team's interests
- If nothing is relevant to the team, respond briefly and do not call _write_email
- Keep newsletters concise but informative
- Focus on actionable insights and practical value
- Format content with proper markdown for readability

Remember: Call _write_email only when you have relevant content; otherwise do not call the tool.""",
            tools=tools,
            markdown=True
        )
