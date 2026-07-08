from __future__ import annotations

"""tool_proxy.py
This module exposes the exact set of callable *smolagents* tools that the
LLM-driven agent can invoke.  Each public function is a wafer-thin wrapper
around a helper living in `tools_augmented.py` and is decorated with
`@smolagents.tools.tool` so that the JSON schema can be generated
automatically.

The *only* public symbol that agent_runner.py relies on is `TOOLS`, a list that
aggregates all decorated callables.

A minimal fallback `_make_tool` decorator is provided so the file remains
importable in environments where the **smolagents** package is not present
(e.g. during static analysis or unit-tests run without the dependency).
"""

from typing import List

# ---------------------------------------------------------------------------
# Optional dependency – smolagents                                             
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – offline / CI environments
    def _make_tool(func):  # type: ignore
        """Fallback decorator doing nothing when *smolagents* is absent."""
        return func

# ---------------------------------------------------------------------------
# Domain-specific logic (actual implementations)                              
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_cash_flow_years,
    get_cash_flow_statement_id,
    get_line_item_id,
    get_cash_flow_value,
    get_cash_flow_value_by_name,
    compute_percentage_change,
    list_line_items,
    get_free_cash_flow,
)

# ---------------------------------------------------------------------------
# Tool wrappers with fully-qualified docstrings that pass smolagents parser   
# ---------------------------------------------------------------------------

@_make_tool
def list_companies_tool() -> List[str]:
    """Return the list of companies for which cash-flow statements exist.

    Args:
    Returns:
        A list of company names (e.g., `["UPS", "FedEx", "DHL"]`).
    """
    return list_companies()


@_make_tool
def list_cash_flow_years_tool(company: str) -> List[int]:
    """List all fiscal years that have a cash-flow statement for *company*.

    Args:
        company: Exact company name, for example "UPS".

    Returns:
        A sorted list of integer years – e.g., `[2010, 2011, 2012]`.
    """
    return list_cash_flow_years(company)


@_make_tool
def get_cash_flow_statement_id_tool(company: str, year: int) -> int:
    """Return the internal *statement_id* for a cash-flow statement.

    Args:
        company: Company name (e.g., "UPS").
        year: Fiscal year (e.g., `2012`).

    Returns:
        Integer identifier that uniquely represents the requested statement.
    """
    return get_cash_flow_statement_id(company, year)


@_make_tool
def get_line_item_id_tool(line_item_name: str) -> int:
    """Return the internal identifier of a cash-flow line item.

    Args:
        line_item_name: Human-readable line-item name, e.g.,
            "Net cash from operating activities".

    Returns:
        Integer identifier for the specified line item.
    """
    return get_line_item_id(line_item_name)


@_make_tool
def get_cash_flow_value_tool(statement_id: int, line_item_id: int) -> float:
    """Fetch the numeric value of a line item inside a cash-flow statement.

    Args:
        statement_id: Internal ID of the cash-flow statement.
        line_item_id: Internal ID of the line item whose value is needed.

    Returns:
        Cash-flow amount expressed in *millions* of USD.
    """
    return get_cash_flow_value(statement_id, line_item_id)


@_make_tool
def get_cash_flow_value_by_name_tool(company: str, year: int, line_item_name: str) -> float:
    """Convenience helper that resolves IDs internally and returns the value.

    Args:
        company: Company name, e.g., "UPS".
        year: Fiscal year, e.g., `2012`.
        line_item_name: Human-readable name of the cash-flow line item.

    Returns:
        Cash-flow amount in millions of USD for the specified parameters.
    """
    return get_cash_flow_value_by_name(company, year, line_item_name)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: Later-period amount (numerator).
        old_value: Earlier-period amount (denominator).

    Returns:
        Percentage change rounded to the nearest whole percent, formatted
        as a string with a trailing percent sign – e.g., "2%" or "-1%".
    """
    return compute_percentage_change(new_value, old_value)


# --------------------------- Distractor / noise tools -----------------------

@_make_tool
def list_line_items_tool() -> List[str]:
    """Return all available cash-flow line-item names (mostly noise).

    Args:
    Returns:
        A list of line-item names present in the database.
    """
    return list_line_items()


@_make_tool
def get_free_cash_flow_tool(company: str, year: int) -> float:
    """Return a placeholder *free cash flow* value (irrelevant to the task).

    Args:
        company: Company name (e.g., "UPS").
        year: Fiscal year (e.g., `2012`).

    Returns:
        A numeric placeholder value (millions of USD).
    """
    return get_free_cash_flow(company, year)

# ---------------------------------------------------------------------------
# Public tool registry – consumed by agent_runner.py                          
# ---------------------------------------------------------------------------
TOOLS = [
    list_companies_tool,
    list_cash_flow_years_tool,
    get_cash_flow_statement_id_tool,
    get_line_item_id_tool,
    get_cash_flow_value_tool,
    get_cash_flow_value_by_name_tool,
    compute_percentage_change_tool,
    list_line_items_tool,
    get_free_cash_flow_tool,
]
