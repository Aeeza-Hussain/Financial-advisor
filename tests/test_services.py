"""Unit tests for the service layer — pure logic, no ADK or network
dependency required."""

import pytest
from pydantic import ValidationError

from financial_advisor.exceptions import CalculationError
from financial_advisor.schemas import (
    BudgetRequest, DebtItem, DebtPayoffRequest, ForecastRequest, GoalRequest,
)
from financial_advisor.services import BudgetService, DebtService, ForecastService, GoalService


# --------------------------------------------------------------- Budget

def test_calculates_remaining_budget_correctly():
    request = BudgetRequest(income=3000, expenses={"rent": 1000, "food": 400})
    result = BudgetService().calculate(request)
    assert result.total_expenses == 1400
    assert result.remaining == 1600
    assert result.is_overspending is False


def test_flags_overspending():
    request = BudgetRequest(income=1000, expenses={"rent": 900, "food": 300})
    result = BudgetService().calculate(request)
    assert result.is_overspending is True


def test_rejects_negative_income():
    with pytest.raises(ValidationError):
        BudgetRequest(income=-500, expenses={"rent": 100})


# ----------------------------------------------------------------- Debt

def test_avalanche_prioritizes_highest_interest_rate():
    debts = [
        DebtItem(name="Card A", balance=1000, interest_rate=25, min_payment=50),
        DebtItem(name="Card B", balance=1000, interest_rate=10, min_payment=50),
    ]
    request = DebtPayoffRequest(debts=debts, strategy="avalanche", extra_payment=100)
    result = DebtService().calculate_payoff(request)
    assert result.payoff_order[0] == "Card A"


def test_snowball_prioritizes_smallest_balance():
    debts = [
        DebtItem(name="Card A", balance=1000, interest_rate=25, min_payment=50),
        DebtItem(name="Card B", balance=300, interest_rate=10, min_payment=50),
    ]
    request = DebtPayoffRequest(debts=debts, strategy="snowball", extra_payment=100)
    result = DebtService().calculate_payoff(request)
    assert result.payoff_order[0] == "Card B"


def test_schedule_matches_estimated_total():
    """Regression test for the fabrication bug found during testing:
    per-debt schedule months must sum consistently with the real total."""
    debts = [
        DebtItem(name="Card A", balance=500, interest_rate=22, min_payment=50),
        DebtItem(name="Card B", balance=900, interest_rate=18, min_payment=50),
    ]
    request = DebtPayoffRequest(debts=debts, strategy="avalanche", extra_payment=100)
    result = DebtService().calculate_payoff(request)
    assert result.schedule[-1].months_to_clear == result.estimated_months_to_debt_free
    assert len(result.schedule) == len(debts)


def test_raises_when_minimum_payments_never_cover_interest():
    debts = [DebtItem(name="Card A", balance=100_000, interest_rate=99, min_payment=1)]
    request = DebtPayoffRequest(debts=debts, strategy="avalanche", extra_payment=0)
    with pytest.raises(CalculationError):
        DebtService().calculate_payoff(request)


# ----------------------------------------------------------------- Goal

def test_calculates_progress_and_required_contribution():
    request = GoalRequest(goal_name="Emergency Fund", target_amount=6000, current_saved=1500, months_remaining=9)
    result = GoalService().track_progress(request)
    assert result.progress_percent == 25.0
    assert result.monthly_contribution_required == 500.0


# ------------------------------------------------------------- Forecast

def test_projects_positive_cash_flow_correctly():
    request = ForecastRequest(monthly_income=4000, monthly_expenses=3000, months=3)
    result = ForecastService().forecast(request)
    assert result.final_balance == 3000
    assert [p.projected_balance for p in result.projection] == [1000, 2000, 3000]