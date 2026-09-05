"""Pydantic schemas for every domain: budget, debt, goals, forecast.
Single source of truth for valid tool input/output shapes."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

# ---------------------------------------------------------------- Budget

class BudgetRequest(BaseModel):
    income: float = Field(gt=0, description="Monthly income. Must be positive.")
    expenses: dict[str, float] = Field(min_length=1)

    @field_validator("expenses")
    @classmethod
    def expenses_non_negative(cls, value: dict[str, float]) -> dict[str, float]:
        for category, amount in value.items():
            if amount < 0:
                raise ValueError(f"Expense amount for '{category}' cannot be negative.")
        return value


class CategoryBreakdown(BaseModel):
    category: str
    amount: float
    percent_of_income: float


class BudgetResult(BaseModel):
    income: float
    total_expenses: float
    remaining: float
    is_overspending: bool
    category_breakdown: list[CategoryBreakdown]


# ------------------------------------------------------------------ Debt

class DebtItem(BaseModel):
    name: str = Field(min_length=1)
    balance: float = Field(gt=0)
    interest_rate: float = Field(ge=0, le=100)
    min_payment: float = Field(gt=0)


class DebtPayoffRequest(BaseModel):
    debts: list[DebtItem] = Field(min_length=1)
    strategy: Literal["avalanche", "snowball"] = "avalanche"
    extra_payment: float = Field(default=0, ge=0)


class DebtPayoffScheduleItem(BaseModel):
    """Real, simulation-derived payoff point for one debt — prevents the
    LLM from inventing a per-debt breakdown that doesn't match the total."""
    debt_name: str
    months_to_clear: int


class DebtPayoffResult(BaseModel):
    strategy: str
    payoff_order: list[str]
    schedule: list[DebtPayoffScheduleItem]
    estimated_months_to_debt_free: int
    estimated_years: float


# ------------------------------------------------------------------ Goal

class GoalRequest(BaseModel):
    goal_name: str = Field(min_length=1)
    target_amount: float = Field(gt=0)
    current_saved: float = Field(ge=0)
    months_remaining: int = Field(gt=0, le=600)


class GoalResult(BaseModel):
    goal_name: str
    progress_percent: float
    remaining_amount: float
    monthly_contribution_required: float
    is_achievable: bool


# -------------------------------------------------------------- Forecast

class ForecastRequest(BaseModel):
    monthly_income: float = Field(ge=0)
    monthly_expenses: float = Field(ge=0)
    months: int = Field(gt=0, le=360)


class MonthlyProjection(BaseModel):
    month: int
    projected_balance: float


class ForecastResult(BaseModel):
    net_monthly_change: float
    projection: list[MonthlyProjection]
    final_balance: float