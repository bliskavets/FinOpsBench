from __future__ import annotations

"""tool_proxy.py

This module acts as a thin glue-layer between the *domain* helper functions
implemented in ``tools_augmented.py`` and the *smolagents* runtime used in
``agent_runner.py``.  Each public function from the toolkit is wrapped with the
``@tool`` decorator so that the agent can discover, validate and invoke the
functions through the standard JSON-based tool-calling protocol.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the domain helpers we want to expose to the LLM agent
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_item_name_to_id,
    list_years_with_data_for_item,
    fetch_amount_for_item_year,
    compute_average,
    # The following two are deliberately irrelevant to the core task but are
    # exposed to mirror the full environment available to the agent.
    get_total_debt_for_year,
    get_random_financial_quote,
)

# ---------------------------------------------------------------------------
# Wrap each helper with the @_make_tool decorator so that *smolagents* can
# generate a JSONSchema for the function signature and docstring.
# ---------------------------------------------------------------------------


@_make_tool
def resolve_item_name_to_id_tool(item_name: str) -> int:  # noqa: D401
    """Return the *item_id* for the specified financial-statement line item.

    Args:
        item_name: Human-readable description of the line item (e.g.,
            ``"Short-term borrowings"``).

    Returns:
        Integer primary-key that uniquely identifies the item inside the
        synthetic SQLite database.
    """

    return resolve_item_name_to_id(item_name)


@_make_tool
def list_years_with_data_for_item_tool(item_id: int) -> List[int]:
    """List all fiscal years for which the given *item_id* has recorded data.

    Args:
        item_id: Internal identifier obtained via
            ``resolve_item_name_to_id_tool``.

    Returns:
        Sorted list of integer years (e.g., ``[2013, 2014]``).
    """

    return list_years_with_data_for_item(item_id)


@_make_tool
def fetch_amount_for_item_year_tool(item_id: int, year: int) -> float:
    """Retrieve the numeric amount (in millions of USD) for *item_id* / *year*.

    Args:
        item_id: Database identifier of the desired financial-statement line
            item.
        year: Fiscal year for which the amount should be returned.

    Returns:
        Monetary value expressed in millions of dollars.
    """

    return fetch_amount_for_item_year(item_id, year)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of *values*, rounded to two decimal places.

    Args:
        values: Non-empty list of floating-point numbers.

    Returns:
        Average of the supplied numbers rounded to 2 decimals.
    """

    return compute_average(values)


# --------------------------- Distractor tools -----------------------------


@_make_tool
def get_total_debt_for_year_tool(year: int) -> float:
    """Return the *total debt* figure for the specified fiscal year.

    (This tool is not needed for the current question but is included to match
    the complete toolkit available in the environment.)

    Args:
        year: Fiscal year of interest.

    Returns:
        Total debt amount (millions of USD).
    """

    return get_total_debt_for_year(year)


@_make_tool
def get_random_financial_quote_tool() -> str:
    """Return a (deterministic) motivational finance quote.

    Provided purely as a distraction; does not aid in solving the numeric
    query.

    Returns:
        A short finance-related quote string.
    """

    return get_random_financial_quote()


# ---------------------------------------------------------------------------
# Export the list of tools that ``agent_runner.py`` will import.
# ---------------------------------------------------------------------------

TOOLS = [
    resolve_item_name_to_id_tool,
    list_years_with_data_for_item_tool,
    fetch_amount_for_item_year_tool,
    compute_average_tool,
    get_total_debt_for_year_tool,
    get_random_financial_quote_tool,
]
