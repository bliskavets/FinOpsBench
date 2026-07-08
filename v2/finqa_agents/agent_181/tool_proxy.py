from __future__ import annotations

"""tool_proxy.py

This file exposes the tool wrappers that *smolagents* needs so that the
`agent_runner.py` script can construct a `ToolCallingAgent` without having to
know the implementation details.  Each public function here is a very thin
wrapper over the corresponding helper in `tools_augmented.py`, decorated with
`@_make_tool` so that it becomes a *smolagents* `Tool` object.  Finally, all
wrapped tools are collected in the ``TOOLS`` list that `agent_runner.py`
expects to import.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Low-level implementation functions (already implemented & tested)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    list_metric_types,
    get_metric_value,
    calculate_percentage_change,
    format_percentage,
    get_company_sector,  # benign distractor but still exposed
)

###############################################################################
# TOOL WRAPPERS – visible to the LLM
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:  # noqa: D401
    """Return the internal identifier for *company_name*.

    Args:
        company_name: The exact company name as it appears in disclosures
            (case-insensitive match).

    Returns:
        The ``company_id`` that the database uses for the specified company.
    """

    return get_company_id(company_name)


@_make_tool
def list_metric_types_tool(company_id: int) -> List[str]:  # type: ignore
    """List all metric types that exist for a company.

    Args:
        company_id: The numeric identifier obtained from ``get_company_id_tool``.

    Returns:
        A list such as ``["indexed_total_return", "price", ...]``.
    """

    return list_metric_types(company_id)


@_make_tool
def get_metric_value_tool(company_id: int, metric_type: str, label: str) -> float:  # noqa: E501
    """Fetch the numeric value for a given metric.

    Args:
        company_id: The numeric identifier for the company.
        metric_type: The metric to retrieve (e.g. ``"indexed_total_return"``).
        label: Disclosure label such as ``"12/15"``.

    Returns:
        The requested metric value as a float.
    """

    return get_metric_value(company_id, metric_type, label)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float) -> float:  # noqa: E501
    """Compute percentage change between *start_value* and *end_value*.

    Args:
        start_value: The beginning numeric value.
        end_value:   The ending numeric value.

    Returns:
        The percentage change expressed as a float (e.g. ``24.7`` means 24.7 %).
    """

    return calculate_percentage_change(start_value, end_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:  # noqa: D401
    """Format *value* as a percentage string.

    Args:
        value:    Numeric percentage value (e.g. ``24.678``).
        decimals: Number of decimal places to keep (default ``1``).

    Returns:
        A human-readable percentage string such as ``"24.7%"``.
    """

    return format_percentage(value, decimals)


@_make_tool
def get_company_sector_tool(company_name: str) -> str:  # noqa: D401
    """Return the reported sector for *company_name* (mostly a distractor).

    Args:
        company_name: Exact company name (case-insensitive).

    Returns:
        The sector/industry string stored in the database.
    """

    return get_company_sector(company_name)


# ---------------------------------------------------------------------------
# Aggregate all tools so that agent_runner can import them directly
# ---------------------------------------------------------------------------

TOOLS = [
    get_company_id_tool,
    list_metric_types_tool,
    get_metric_value_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
    get_company_sector_tool,  # included even though it is not strictly needed
]