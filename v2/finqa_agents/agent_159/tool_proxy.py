from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the *exact* list of tool objects that `agent_runner.py`
imports when it constructs a `smolagents.ToolCallingAgent`.

The implementation simply wraps the public helpers defined in
`tools_augmented.py` with the `@smolagents.tools.tool` decorator so that each
wrapper becomes a *Tool* instance understood by **smolagents**.

Nothing in here performs any business logic – every wrapper is a very thin
pass-through layer whose sole purpose is to satisfy the JSON-schema
requirements imposed by the function-calling API.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying helper functions that actually do the work
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_company_names,
    get_company_income_statement,
    list_income_statement_line_items,
    get_numeric_value,
    calculate_percentage_ratio,
    format_ratio_as_percentage,
    get_random_metric,
)

# ---------------------------------------------------------------------------
# Thin tool wrappers (docstrings are mandatory for JSON schema generation)
# ---------------------------------------------------------------------------


@_make_tool
def search_company_names_tool(keyword: str) -> List[str]:  # type: ignore[valid-type]
    """Return company names that contain *keyword* (case-insensitive).

    Args:
        keyword: Substring to look for inside each company name.

    Returns:
        A list of matching company names.
    """

    return search_company_names(keyword)


@_make_tool
def get_company_income_statement_tool(company_name: str) -> int:  # type: ignore[valid-type]
    """Get the identifier of *company_name*'s income statement.

    Args:
        company_name: Exact company name (case-insensitive).

    Returns:
        Internal integer ID that uniquely identifies the company’s income
        statement.  This ID is required by other tools for follow-up queries.
    """

    return get_company_income_statement(company_name)


@_make_tool
def list_income_statement_line_items_tool(statement_id: int) -> List[str]:  # type: ignore[valid-type]
    """List textual names of all line items in the specified income statement.

    Args:
        statement_id: Identifier previously returned by
            `get_company_income_statement_tool`.

    Returns:
        Sorted list of line-item descriptions.
    """

    return list_income_statement_line_items(statement_id)


@_make_tool
def get_numeric_value_tool(
    statement_id: int,
    line_item_name: str,
    fiscal_year: int,
) -> float:  # type: ignore[valid-type]
    """Fetch the numeric *value* for a given (statement, line-item, year).

    Args:
        statement_id: Income-statement identifier.
        line_item_name: Exact textual name of the desired line item.
        fiscal_year: Four-digit fiscal year (e.g. 2008).

    Returns:
        The numeric value stored in the database.
    """

    return get_numeric_value(statement_id, line_item_name, fiscal_year)


@_make_tool
def calculate_percentage_ratio_tool(numerator: float, denominator: float) -> float:  # type: ignore[valid-type]
    """Compute *numerator / denominator* expressed as a percentage.

    Args:
        numerator: Value in the numerator.
        denominator: Value in the denominator (must be non-zero).

    Returns:
        Ratio multiplied by 100.
    """

    return calculate_percentage_ratio(numerator, denominator)


@_make_tool
def format_ratio_as_percentage_tool(value: Union[int, float], decimals: int = 1) -> str:  # type: ignore[valid-type]
    """Format a numeric percentage with a trailing "%" sign.

    Args:
        value: Numeric percentage (e.g. 94.9).
        decimals: Number of decimal places to show (default = 1).

    Returns:
        Human-readable percentage string such as "94.9%".
    """

    return format_ratio_as_percentage(value, decimals)


# ---------------------------------------------------------------------------
# Distractor / noise tool – included for parity with the full agent toolset
# ---------------------------------------------------------------------------


@_make_tool
def get_random_metric_tool(company_name: str, year: int) -> float:  # type: ignore[valid-type]
    """Return a pseudo-random metric unrelated to the main task.

    Args:
        company_name: Exact company name.
        year: Fiscal year of interest.

    Returns:
        A random float useful only as a distractor.
    """

    return get_random_metric(company_name, year)


# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    search_company_names_tool,
    get_company_income_statement_tool,
    list_income_statement_line_items_tool,
    get_numeric_value_tool,
    calculate_percentage_ratio_tool,
    format_ratio_as_percentage_tool,
    get_random_metric_tool,  # distractor
]