"""Custom exception hierarchy for the financial advisor domain."""


class FinancialAdvisorError(Exception):
    """Base exception for all domain-specific errors."""


class CalculationError(FinancialAdvisorError):
    """Raised when a financial calculation cannot be completed safely."""