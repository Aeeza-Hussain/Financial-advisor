"""ADK-facing tools — thin wrappers around services.py. Each tool
validates input via a schema, delegates to a service, and converts any
failure into a structured, LLM-consumable error response. No business
logic lives here."""

from pydantic import ValidationError as PydanticValidationError

from .exceptions import CalculationError
from .logging_config import get_logger
from .schemas import BudgetRequest, DebtPayoffRequest, ForecastRequest, GoalRequest
from .services import BudgetService, DebtService, ForecastService, GoalService
from .utils import format_validation_error

logger = get_logger(__name__)

_budget_service = BudgetService()
_debt_service = DebtService()
_goal_service = GoalService()
_forecast_service = ForecastService()


def web_search(query: str, max_results: int = 5) -> dict:
    """Searches the web using DuckDuckGo and returns relevant results.

    Args:
        query: The search query string.
        max_results: Maximum number of results to return (default 5).

    Returns:
        dict with status "success" and a list of search results, or
        status "error" if the search fails.
    """
    try:
        from duckduckgo_search import DDGS

        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))

        if not results:
            return {"status": "success", "results": [], "message": "No results found."}

        formatted = [
            {
                "title": r.get("title", ""),
                "snippet": r.get("body", ""),
                "url": r.get("href", ""),
            }
            for r in results
        ]
        return {"status": "success", "results": formatted}
    except Exception as exc:
        logger.error("web_search failed: %s", exc)
        return {"status": "error", "message": f"Search failed: {exc}"}



def calculate_budget(income: float, expenses: dict) -> dict:
    """Calculates remaining budget and per-category spend percentage.

    Args:
        income: Monthly income. Must be positive.
        expenses: Category name mapped to amount spent, e.g. {"rent": 500.0}.

    Returns:
        dict with status "success" and the full breakdown, or status
        "error" with a human-readable message if input is invalid.
    """
    try:
        request = BudgetRequest(income=income, expenses=expenses)
        result = _budget_service.calculate(request)
        return {"status": "success", **result.model_dump()}
    except PydanticValidationError as exc:
        logger.warning("calculate_budget invalid input: %s", exc)
        return {"status": "error", "message": format_validation_error(exc)}
    except CalculationError as exc:
        logger.error("calculate_budget failed: %s", exc)
        return {"status": "error", "message": str(exc)}


def calculate_debt_payoff(debts: list, strategy: str = "avalanche", extra_payment: float = 0) -> dict:
    """Simulates a debt payoff timeline using avalanche or snowball strategy.

    Args:
        debts: List of dicts, e.g.
            [{"name": "Credit Card", "balance": 2000, "interest_rate": 22.0, "min_payment": 50}].
        strategy: "avalanche" (highest interest first) or "snowball" (smallest balance first).
        extra_payment: Extra amount applied to the priority debt each month.

    Returns:
        dict with status "success", the payoff order, and a real per-debt
        schedule, or status "error" if input is invalid or the plan does
        not converge.
    """
    try:
        request = DebtPayoffRequest(debts=debts, strategy=strategy, extra_payment=extra_payment)
        result = _debt_service.calculate_payoff(request)
        return {"status": "success", **result.model_dump()}
    except PydanticValidationError as exc:
        logger.warning("calculate_debt_payoff invalid input: %s", exc)
        return {"status": "error", "message": format_validation_error(exc)}
    except CalculationError as exc:
        logger.error("calculate_debt_payoff failed: %s", exc)
        return {"status": "error", "message": str(exc)}


def track_goal_progress(goal_name: str, target_amount: float, current_saved: float, months_remaining: int) -> dict:
    """Calculates progress toward a savings goal and required monthly contribution.

    Args:
        goal_name: Name of the goal, e.g. "Emergency Fund".
        target_amount: Total amount needed.
        current_saved: Amount already saved.
        months_remaining: Months left until the target date.

    Returns:
        dict with status "success" and progress details, or status "error"
        if input is invalid.
    """
    try:
        request = GoalRequest(
            goal_name=goal_name,
            target_amount=target_amount,
            current_saved=current_saved,
            months_remaining=months_remaining,
        )
        result = _goal_service.track_progress(request)
        return {"status": "success", **result.model_dump()}
    except PydanticValidationError as exc:
        logger.warning("track_goal_progress invalid input: %s", exc)
        return {"status": "error", "message": format_validation_error(exc)}


def forecast_cash_flow(monthly_income: float, monthly_expenses: float, months: int = 12) -> dict:
    """Projects month-by-month cash flow using a linear model.

    Args:
        monthly_income: Expected monthly income.
        monthly_expenses: Expected monthly expenses.
        months: Number of months to project (max 360).

    Returns:
        dict with status "success" and the full projection, or status
        "error" if input is invalid.
    """
    try:
        request = ForecastRequest(monthly_income=monthly_income, monthly_expenses=monthly_expenses, months=months)
        result = _forecast_service.forecast(request)
        return {"status": "success", **result.model_dump()}
    except PydanticValidationError as exc:
        logger.warning("forecast_cash_flow invalid input: %s", exc)
        return {"status": "error", "message": format_validation_error(exc)}