from __future__ import annotations

"""tool_proxy.py

Wrap the helper functions defined in *tools_augmented.py* with the
`@smolagents.tools.tool` decorator so that HuggingFace **smolagents** can
turn them into JSON-schema compliant tools.  The decorated callables are
exported through the list variable `TOOLS`, which is imported by
`agent_runner.py`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_statement_ids,
    list_available_metrics,
    get_metric_id,
    get_metric_amount,
    list_years_with_statement_type,
    calculate_absolute_percentage_change,
)

# ---------------------------------------------------------------------------
# Thin wrappers – each must have a fully-specified docstring so that the
# `smolagents` JSON-schema generator can succeed.
# ---------------------------------------------------------------------------


@_make_tool
def list_statement_ids_tool(year: int, statement_type: str = "income") -> List[int]:
    """Return IDs of financial statements that match *year* and *statement_type*.

    Args:
        year: Fiscal year of interest (e.g. ``2011``).
        statement_type: Kind of statement such as ``"income"``, ``"balance"``
            or ``"cash_flow"``.  Defaults to ``"income"``.

    Returns:
        A (possibly empty) list of integer ``statement_id`` values sorted in
        ascending order.
    """

    return list_statement_ids(year, statement_type)


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """List **all** metric names stored in the database.

    Args:
        None

    Returns:
        A sorted list of metric name strings (noise included).
    """

    return list_available_metrics()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a human-readable *metric_name* to its internal numeric ID.

    Args:
        metric_name: Label such as ``"net_revenue"``.

    Returns:
        The integer ``metric_id`` corresponding to *metric_name*.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_metric_amount_tool(statement_id: int, metric_id: int) -> float:
    """Retrieve the amount (in millions USD) for *metric_id* on *statement_id*.

    Args:
        statement_id: Primary-key from the ``financial_statements`` table.
        metric_id: Primary-key from the ``metrics`` table.

    Returns:
        Monetary amount expressed in *millions* of USD.
    """

    return get_metric_amount(statement_id, metric_id)


@_make_tool
def list_years_with_statement_type_tool(statement_type: str = "income") -> List[int]:
    """Return fiscal years that contain at least one *statement_type* record.

    Args:
        statement_type: Type of statement to query for (default ``"income"``).

    Returns:
        Sorted list of years (integers) for which such statements exist.
    """

    return list_years_with_statement_type(statement_type)


@_make_tool
def calculate_absolute_percentage_change_tool(start_amount: float, end_amount: float) -> float:
    """Compute the absolute percentage change from *start_amount* to *end_amount*.

    Args:
        start_amount: Base value.
        end_amount: New value after change.

    Returns:
        Absolute percentage change, e.g. ``15.1`` means *15.1 %*.
    """

    return calculate_absolute_percentage_change(start_amount, end_amount)


# ---------------------------------------------------------------------------
# Export list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_statement_ids_tool,
    list_available_metrics_tool,
    get_metric_id_tool,
    get_metric_amount_tool,
    list_years_with_statement_type_tool,
    calculate_absolute_percentage_change_tool,
]

__all__ = ["TOOLS"]