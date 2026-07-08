from __future__ import annotations

"""tool_proxy.py

This file exposes the *exact* same callable surface as tools_augmented.py but
in the format expected by **smolagents**.  Each helper from tools_augmented.py
is wrapped with the @_make_tool decorator so that JSON schemas can be derived
automatically and the agent in *agent_runner.py* can call them.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_metrics_by_category,
    get_metric_id,
    list_final_reports_for_year,
    get_metric_value,
    compute_percentage_change,
    list_preliminary_reports_for_year,
)

###############################################################################
# 🛠  Thin wrappers around the underlying domain helpers
###############################################################################


@_make_tool
def list_metrics_by_category_tool(category: str) -> List[str]:
    """Return *names* of all metrics that belong to the supplied **category**.

    Args:
        category: High-level bucket such as "liquidity" or "balance_sheet".

    Returns:
        List of metric names whose ``category`` column matches the argument.
    """

    return list_metrics_by_category(category)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D401 – wrapper
    """Translate a human-readable ``metric_name`` to its internal integer ID.

    Args:
        metric_name: Exact name of the metric (e.g. "total_deposits").

    Returns:
        Integer ``metric_id`` used in the SQLite schema.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_final_reports_for_year_tool(fiscal_year: int) -> List[int]:
    """List IDs of *final* (audited) yearly reports for ``fiscal_year``.

    Args:
        fiscal_year: Year for which audited report IDs are requested (e.g. 2017).

    Returns:
        List of ``report_id`` integers corresponding to audited statements.
    """

    return list_final_reports_for_year(fiscal_year)


@_make_tool
def get_metric_value_tool(report_id: int, metric_id: int) -> float:
    """Retrieve the numeric value (in millions USD) for a given metric/report.

    Args:
        report_id: Identifier returned by *list_final_reports_for_year*.
        metric_id: Identifier returned by *get_metric_id*.

    Returns:
        The ``amount_mil`` value as a float.
    """

    return get_metric_value(report_id, metric_id)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float, decimals: int = 1) -> str:
    """Compute percentage change from ``old_value`` to ``new_value``.

    Args:
        new_value: Numerator (typically the more recent period).
        old_value: Denominator (the prior period).
        decimals:  Number of decimal places to round to (default 1).

    Returns:
        Human-readable percentage string (e.g. "-1.2%").
    """

    return compute_percentage_change(new_value, old_value, decimals)


@_make_tool
def list_preliminary_reports_for_year_tool(fiscal_year: int) -> List[int]:
    """Return IDs of *preliminary* (non-audited) reports for ``fiscal_year``.

    This is primarily a distractor tool – the optimal policy does **not** need
    it, but it is exposed here for completeness and to mirror the system
    prompt.

    Args:
        fiscal_year: Year whose preliminary report IDs are requested.

    Returns:
        List of ``report_id`` integers.
    """

    return list_preliminary_reports_for_year(fiscal_year)


###############################################################################
# 📜  List of tools consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_metrics_by_category_tool,
    get_metric_id_tool,
    list_final_reports_for_year_tool,
    get_metric_value_tool,
    compute_percentage_change_tool,
    list_preliminary_reports_for_year_tool,
]
