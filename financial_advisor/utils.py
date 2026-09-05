"""Shared utility functions used across the tools layer."""

from pydantic import ValidationError


def format_validation_error(exc: ValidationError) -> str:
    """Converts a pydantic ValidationError into one concise message —
    the LLM only needs one clear signal per failed call, not a full dump."""
    first_error = exc.errors()[0]
    field = ".".join(str(loc) for loc in first_error["loc"])
    return f"Invalid input for '{field}': {first_error['msg']}"