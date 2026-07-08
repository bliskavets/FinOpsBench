"""tool_proxy.py
=================
This module exposes the *finance* helper functions defined in
`tools_augmented.py` as *smolagents*-compatible tools.  The list of exported
Tool objects is available via the public variable `TOOLS`, which is imported
by `agent_runner.py`.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool  # decorator that converts a
# plain python function into a Tool object understood by *smolagents*

# ---------------------------------------------------------------------------
# Import the underlying domain-specific helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id,
    list_assumption_type_descriptions,
    get_assumption_type_id,
    list_years_with_values,
    get_assumption_value,
    get_all_values,
    compute_percentage_change,
    get_average_assumption_value,
)

# ---------------------------------------------------------------------------
# Thin wrappers – every function keeps the original signature but is now
# decorated with @_make_tool so that *smolagents* recognises it.
# ---------------------------------------------------------------------------


@_make_tool
def list_company_names_tool() -> List[str]:
    """Return all company names available in the database.

    Returns:
        A list of company names sorted alphabetically.
    """

    return list_company_names()


@_make_tool
def get_company_id_tool(name: str) -> Optional[int]:
    """Translate a company *name* into its internal numeric identifier.

    Args:
        name: Exact company name as stored in the database (case-sensitive).
    Returns:
        The integer ID if the company exists, else **None**.
    """

    return get_company_id(name)


@_make_tool
def list_assumption_type_descriptions_tool() -> List[str]:
    """List every assumption-type description available in the database.

    Returns:
        A list of assumption-type descriptions (e.g. "expected volatility").
    """

    return list_assumption_type_descriptions()


@_make_tool
def get_assumption_type_id_tool(description: str) -> Optional[int]:
    """Return the numeric identifier for a given assumption *description*.

    Args:
        description: The assumption description string (e.g. "expected volatility").
    Returns:
        The corresponding `assumption_type_id` or **None** if not found.
    """

    return get_assumption_type_id(description)


@_make_tool
def list_years_with_values_tool(company_id: int, assumption_type_id: int) -> List[int]:
    """List fiscal years that have recorded values for a company / assumption.

    Args:
        company_id: Numeric company identifier.
        assumption_type_id: Numeric assumption-type identifier.
    Returns:
        A sorted list of fiscal years with available data.
    """

    return list_years_with_values(company_id, assumption_type_id)


@_make_tool
def get_assumption_value_tool(company_id: int, assumption_type_id: int, year: int) -> Optional[float]:
    """Retrieve the numeric value for a (company, assumption type, year) triple.

    Args:
        company_id: Company ID.
        assumption_type_id: Assumption type ID.
        year: Fiscal year.
    Returns:
        The numeric value if present, else **None**.
    """

    return get_assumption_value(company_id, assumption_type_id, year)


@_make_tool
def get_all_values_tool(company_id: int, assumption_type_id: int) -> List[Tuple[int, float]]:
    """Return every (year, value) pair for the given company & assumption.

    Args:
        company_id: Company ID.
        assumption_type_id: Assumption type ID.
    Returns:
        A list of `(year, value)` tuples ordered by ascending year.
    """

    return get_all_values(company_id, assumption_type_id)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Compute the percent change from *old_value* to *new_value*.

    Args:
        old_value: Base-year numeric value.
        new_value: Comparison-year numeric value.
        decimals: Decimal places in the formatted result.
    Returns:
        A human-readable percentage string, e.g. "5.2%".
    """

    return compute_percentage_change(old_value, new_value, decimals)


# A decoy / auxiliary tool (not required for the optimal reasoning chain)

@_make_tool
def get_average_assumption_value_tool(
    company_id: int, assumption_type_id: int, start_year: int, end_year: int
) -> Optional[float]:
    """Return the average value across a fiscal-year range (inclusive).

    Args:
        company_id: Company ID.
        assumption_type_id: Assumption type ID.
        start_year: First fiscal year (inclusive).
        end_year: Last fiscal year (inclusive).
    Returns:
        Average numeric value if data exist, else **None**.
    """

    return get_average_assumption_value(company_id, assumption_type_id, start_year, end_year)


# ---------------------------------------------------------------------------
# Publicly exported list of Tool objects – imported by `agent_runner.py`.
# ---------------------------------------------------------------------------

TOOLS = [
    list_company_names_tool,
    get_company_id_tool,
    list_assumption_type_descriptions_tool,
    get_assumption_type_id_tool,
    list_years_with_values_tool,
    get_assumption_value_tool,
    get_all_values_tool,
    compute_percentage_change_tool,
    get_average_assumption_value_tool,  # decoy
]
