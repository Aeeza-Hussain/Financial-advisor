"""Business logic for every domain. Pure Python, no ADK dependency —
unit-testable without running the agent."""

from .exceptions import CalculationError
from .logging_config import get_logger
from .schemas import (
    BudgetRequest, BudgetResult, CategoryBreakdown,
    DebtPayoffRequest, DebtPayoffResult, DebtPayoffScheduleItem,
    ForecastRequest, ForecastResult, MonthlyProjection,
    GoalRequest, GoalResult,
)

logger = get_logger(__name__)

_MAX_SIMULATION_MONTHS = 600  # 50-year safety ceiling against infinite loops.


class BudgetService:
    def calculate(self, request: BudgetRequest) -> BudgetResult:
        try:
            total_expenses = sum(request.expenses.values())
            remaining = request.income - total_expenses

            breakdown = [
                CategoryBreakdown(
                    category=category,
                    amount=amount,
                    percent_of_income=round((amount / request.income) * 100, 1),
                )
                for category, amount in request.expenses.items()
            ]

            result = BudgetResult(
                income=request.income,
                total_expenses=total_expenses,
                remaining=remaining,
                is_overspending=remaining < 0,
                category_breakdown=breakdown,
            )
            logger.info("Budget calculated: income=%.2f remaining=%.2f", request.income, remaining)
            return result

        except ZeroDivisionError as exc:
            raise CalculationError("Income must be greater than zero to calculate percentages.") from exc


class DebtService:
    def calculate_payoff(self, request: DebtPayoffRequest) -> DebtPayoffResult:
        ordered = self._order_by_strategy(request)
        working_balances = {debt.name: debt.balance for debt in ordered}
        schedule: list[DebtPayoffScheduleItem] = []
        cleared = set()
        months = 0

        while any(balance > 0 for balance in working_balances.values()):
            months += 1
            if months > _MAX_SIMULATION_MONTHS:
                raise CalculationError(
                    "Debt payoff plan does not converge within 50 years. "
                    "Minimum payments likely do not cover accruing interest."
                )

            available_extra = request.extra_payment
            target_debt = next((d for d in ordered if working_balances[d.name] > 0), None)

            for debt in ordered:
                if working_balances[debt.name] <= 0:
                    continue

                monthly_interest = working_balances[debt.name] * (debt.interest_rate / 100 / 12)
                payment = debt.min_payment

                if debt is target_debt and available_extra > 0:
                    payment += available_extra
                    available_extra = 0

                working_balances[debt.name] = max(
                    0.0, working_balances[debt.name] + monthly_interest - payment
                )

                if working_balances[debt.name] == 0 and debt.name not in cleared:
                    schedule.append(DebtPayoffScheduleItem(debt_name=debt.name, months_to_clear=months))
                    cleared.add(debt.name)

        result = DebtPayoffResult(
            strategy=request.strategy,
            payoff_order=[debt.name for debt in ordered],
            schedule=schedule,
            estimated_months_to_debt_free=months,
            estimated_years=round(months / 12, 1),
        )
        logger.info("Debt payoff calculated: strategy=%s months=%d", request.strategy, months)
        return result

    @staticmethod
    def _order_by_strategy(request: DebtPayoffRequest) -> list:
        if request.strategy == "avalanche":
            return sorted(request.debts, key=lambda d: d.interest_rate, reverse=True)
        return sorted(request.debts, key=lambda d: d.balance)


class GoalService:
    def track_progress(self, request: GoalRequest) -> GoalResult:
        remaining_amount = request.target_amount - request.current_saved
        progress_percent = round((request.current_saved / request.target_amount) * 100, 1)
        monthly_required = round(remaining_amount / request.months_remaining, 2)

        result = GoalResult(
            goal_name=request.goal_name,
            progress_percent=progress_percent,
            remaining_amount=remaining_amount,
            monthly_contribution_required=monthly_required,
            is_achievable=monthly_required >= 0,
        )
        logger.info("Goal progress calculated: goal=%s progress=%.1f%%", request.goal_name, progress_percent)
        return result


class ForecastService:
    def forecast(self, request: ForecastRequest) -> ForecastResult:
        net_monthly = request.monthly_income - request.monthly_expenses
        running_balance = 0.0
        projection: list[MonthlyProjection] = []

        for month in range(1, request.months + 1):
            running_balance += net_monthly
            projection.append(MonthlyProjection(month=month, projected_balance=round(running_balance, 2)))

        result = ForecastResult(
            net_monthly_change=net_monthly,
            projection=projection,
            final_balance=round(running_balance, 2),
        )
        logger.info("Forecast calculated: months=%d final_balance=%.2f", request.months, result.final_balance)
        return result