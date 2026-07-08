from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions implemented in *tools_augmented.py*
through the `@smolagents.tools.tool` decorator so that they can be invoked by a
`smolagents.ToolCallingAgent`.

The agent-runner expects a single symbol – ``TOOLS`` – which must be a list of
callable *tool* objects created via the decorator.  Each wrapper function
simply forwards to the underlying business-logic function while providing a
clean JSON-serialisable signature for the LLM agent.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *raw* helper functions that do the actual work
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    list_obligation_categories,
    list_maturity_buckets,
    get_total_contractual_cash_obligations,
    get_contractual_cash_due_within_one_year,
    compute_percentage,
    get_long_term_debt_due_within_one_year,
)

###############################################################################
# Wrapper functions – one per underlying helper                               #
###############################################################################

@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year present in the obligations database."""

    return list_fiscal_years()


@_make_tool
def list_obligation_categories_tool() -> List[str]:
    """Return the obligation-category names stored in the database."""

    return list_obligation_categories()


@_make_tool
def list_maturity_buckets_tool() -> List[str]:
    """Return the maturity-bucket labels (e.g. "<1y", "1-3y", …)."""

    return list_maturity_buckets()


@_make_tool
def get_total_contractual_cash_obligations_tool(fiscal_year: int) -> float:
    """Total contractual cash obligations (in millions) for *fiscal_year*.

    Args:
        fiscal_year: Four-digit fiscal year (e.g. ``2011``).
    Returns:
        Total contractual cash obligations expressed in **millions of USD**.
    """

    return get_total_contractual_cash_obligations(fiscal_year)


@_make_tool
def get_contractual_cash_due_within_one_year_tool(fiscal_year: int) -> float:
    """Contractual cash obligations that mature in less than one year.

    Args:
        fiscal_year: Four-digit fiscal year (e.g. ``2011``).
    Returns:
        Amount (in millions of USD) maturing within one year.
    """

    return get_contractual_cash_due_within_one_year(fiscal_year)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, round_to: int = 0) -> str:
    """Compute ``numerator / denominator`` as a percentage string.

    Args:
        numerator: Part value.
        denominator: Whole value.
        round_to: Decimal places to round to (default ``0`` – nearest integer).
    Returns:
        Percentage formatted as a string (e.g. "25%" or "33.33%").
    """

    return compute_percentage(numerator, denominator, round_to)


# ---------------------------------------------------------------------------
# Decoy / distraction tool – *not* required for the optimal solution but
# included to mirror the full augmented tool-set.
# ---------------------------------------------------------------------------

@_make_tool
def get_long_term_debt_due_within_one_year_tool(fiscal_year: int) -> float:
    """Return long-term-debt amount maturing within one year for *fiscal_year*.

    Args:
        fiscal_year: Four-digit fiscal year.
    Returns:
        Amount (in millions of USD).
    """

    return get_long_term_debt_due_within_one_year(fiscal_year)


###############################################################################
# The list imported by *agent_runner.py*
###############################################################################

TOOLS = [
    list_fiscal_years_tool,
    list_obligation_categories_tool,
    list_maturity_buckets_tool,
    get_total_contractual_cash_obligations_tool,
    get_contractual_cash_due_within_one_year_tool,
    compute_percentage_tool,
    get_long_term_debt_due_within_one_year_tool,
]
