"""Agent definitions and application entry point.

Defines both specialist sub-agents (personal_finance_agent,
market_insights_agent) and the root agent that routes between them.

Running `adk web` or `adk run` from the parent directory discovers this
module via financial_advisor/__init__.py and loads `root_agent`.
"""

import os

from google.adk.agents import Agent
from google.adk.tools import FunctionTool

from .config import settings
from .logging_config import configure_logging, get_logger
from .prompts import (
    MARKET_INSIGHTS_AGENT_INSTRUCTION,
    PERSONAL_FINANCE_AGENT_INSTRUCTION,
    ROOT_AGENT_INSTRUCTION,
)
from .tools import calculate_budget, calculate_debt_payoff, forecast_cash_flow, track_goal_progress, web_search

configure_logging()
logger = get_logger(__name__)
logger.info("Initializing financial_advisor agent in '%s' environment.", settings.environment)

# Set Google API key for native Gemini access
if settings.google_api_key:
    os.environ["GOOGLE_API_KEY"] = settings.google_api_key


# ------------------------------------------------------------- Specialists

personal_finance_agent = Agent(
    name="personal_finance_agent",
    model=settings.model_name,
    description=(
        "Handles budgeting, debt payoff planning, savings goal tracking, "
        "and cash flow forecasting using the user's own financial data."
    ),
    instruction=PERSONAL_FINANCE_AGENT_INSTRUCTION,
    tools=[
        FunctionTool(calculate_budget),
        FunctionTool(calculate_debt_payoff),
        FunctionTool(track_goal_progress),
        FunctionTool(forecast_cash_flow),
    ],
)

# Uses DuckDuckGo search for real-time market data.
market_insights_agent = Agent(
    name="market_insights_agent",
    model=settings.market_model_name,
    description="Answers market, economic, and financial news questions using real-time web search.",
    instruction=MARKET_INSIGHTS_AGENT_INSTRUCTION,
    tools=[FunctionTool(web_search)],
)


# ------------------------------------------------------------------- Root

root_agent = Agent(
    name="financial_advisor",
    model=settings.model_name,
    description="Routes financial queries to the appropriate specialist agent.",
    instruction=ROOT_AGENT_INSTRUCTION,
    sub_agents=[personal_finance_agent, market_insights_agent],
)