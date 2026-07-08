from __future__ import annotations

"""
------------------------------------------------------------------------------
 tool_proxy.py
------------------------------------------------------------------------------
A thin *adapter* that exposes the public helpers from ``tools_augmented.py``
as **smolagents** compatible tools.  Each wrapper is decorated with
``@_make_tool`` so that the evaluation harness (agent_runner.py) can import
``TOOLS`` and hand them over to the LLM agent.

NOTE:
• The logic inside every wrapper is just a single call-through to the real
  implementation – no additional intelligence is added here.
• Docstrings include simple parameter descriptions so that smolagents can
  auto-generate the JSON schema required for tool calling.
------------------------------------------------------------------------------
"""

from typing import List, Any

from tools_augmented import (
    list_all_entities,
    search_entities_by_keyword,
    get_entity_type,
    list_available_cumulative_dates,
    get_cumulative_basis_value,
    get_first_and_last_cumulative_values,
    get_fiscal_year_end_date,
    calculate_percentage_return,
    get_latest_dividend,  # distraction – not required by the task
)

from smolagents.tools import tool as _make_tool

###############################################################################
#                                 Wrappers                                   #
###############################################################################


@_make_tool
def list_all_entities_tool() -> List[str]:  # noqa: D401
    """Return every company / index name contained in the finance database."""

    return list_all_entities()


@_make_tool
def search_entities_by_keyword_tool(keyword: str) -> List[str]:  # noqa: D401
    """Find entities whose name contains *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to search for (e.g. "apple").

    Returns:
        A list of matching entity names.
    """

    return search_entities_by_keyword(keyword)


@_make_tool
def get_entity_type_tool(name: str) -> str:  # noqa: D401
    """Return whether *name* refers to a **company** or an **index**.

    Args:
        name: Exact entity name.

    Returns:
        "company", "index" or empty string if not found.
    """

    etype = get_entity_type(name)
    return etype if etype is not None else ""


@_make_tool
def list_available_cumulative_dates_tool(entity_name: str) -> List[str]:  # noqa: D401
    """List dates for which *entity_name* has cumulative-return values.

    Args:
        entity_name: Exact company / index name.

    Returns:
        Sorted list of ISO dates (YYYY-MM-DD).
    """

    return list_available_cumulative_dates(entity_name)


@_make_tool
def get_cumulative_basis_value_tool(entity_name: str, date_iso: str) -> float:  # noqa: D401
    """Fetch the $100-basis cumulative value for *entity_name* on *date_iso*.

    Args:
        entity_name: Exact name.
        date_iso: ISO date (YYYY-MM-DD).

    Returns:
        The cumulative value as a float – NaN when unavailable.
    """

    val = get_cumulative_basis_value(entity_name, date_iso)
    return float(val) if val is not None else float("nan")


@_make_tool
def get_first_and_last_cumulative_values_tool(entity_name: str) -> List[Any]:  # noqa: D401
    """Return first & last cumulative values available for *entity_name*.

    Args:
        entity_name: Name of the company / index.

    Returns:
        [earliest_date, earliest_val, latest_date, latest_val] or [] if none.
    """

    tpl = get_first_and_last_cumulative_values(entity_name)
    return list(tpl) if tpl is not None else []


@_make_tool
def get_fiscal_year_end_date_tool(year: int) -> str:  # noqa: D401
    """Return the fiscal-year-end ISO date (always September-30) for *year*.

    Args:
        year: Four-digit year, e.g. 2011.

    Returns:
        "YYYY-09-30" string.
    """

    return get_fiscal_year_end_date(year)


@_make_tool
def calculate_percentage_return_tool(start_value: float, end_value: float) -> float:  # noqa: D401
    """Compute the percentage change from *start_value* to *end_value*.

    Args:
        start_value: Starting cumulative value.
        end_value: Ending cumulative value.

    Returns:
        Percentage change rounded to the nearest whole percent.
    """

    return calculate_percentage_return(start_value, end_value)


# --------------------------- Distraction tool ------------------------------
@_make_tool
def get_latest_dividend_tool(entity_name: str) -> List[Any]:  # noqa: D401
    """Return the latest dividend record for *entity_name*, if any.

    Args:
        entity_name: Exact company name.

    Returns:
        [ex_date, amount] or an empty list when no dividend exists.
    """

    res = get_latest_dividend(entity_name)
    return list(res) if res is not None else []

###############################################################################
#                               Tool registry                                #
###############################################################################

TOOLS = [
    list_all_entities_tool,
    search_entities_by_keyword_tool,
    get_entity_type_tool,
    list_available_cumulative_dates_tool,
    get_cumulative_basis_value_tool,
    get_first_and_last_cumulative_values_tool,
    get_fiscal_year_end_date_tool,
    calculate_percentage_return_tool,
    get_latest_dividend_tool,  # deliberately superfluous
]
