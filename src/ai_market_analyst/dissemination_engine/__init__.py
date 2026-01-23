"""
Dissemination Engine Module

This module handles the creation and distribution of newsletters to teams.

Components:
- NewsletterDisseminationEngine: Main orchestrator for the newsletter process
- NewsletterAgent: Reasoning agent that decides what information to include
- writeemail: Tool function for saving newsletters to files (static method)

Architecture:
1. For each team, the agent receives ALL available information
2. Agent analyzes team context (topics, interests) 
3. Agent decides which information is relevant
4. Agent creates newsletter and uses writeemail tool to save it
"""

from ai_market_analyst.dissemination_engine.dissemination_engine import NewsletterDisseminationEngine
from ai_market_analyst.dissemination_engine.newsletter_writer import NewsletterAgent

# Expose writeemail as a module-level function for convenience
writeemail = NewsletterAgent.writeemail

__all__ = [
    'NewsletterDisseminationEngine',
    'NewsletterAgent', 
    'writeemail'
]
