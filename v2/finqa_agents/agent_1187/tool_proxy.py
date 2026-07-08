from __future__ import annotations

"""tool_proxy.py – thin wrappers that expose the *augmented* synthetic-finance
functions to HuggingFace's *smolagents* tool-calling framework.

The file is deliberately minimal: every public tool in *tools_augmented.py* is
re-exported here through a wrapper that is decorated with
``@smolagents.tools.tool`` so that the JSON schema required by *smolagents* can
be derived automatically.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import *domain* functions from the richer tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id as _find_company_id,
    get_balance_sheet_statement_id as _get_balance_sheet_statement_id,
    get_statement_metric_value as _get_statement_metric_value,
    calculate_equity as _calculate_equity,
    list_available_metrics as _list_available_metrics,
    get_reported_value as _get_reported_value,
)

###############################################################################
# Wrappers exposed to the LLM (decorated with @smolagents.tools.tool)
###############################################################################


@_make_tool
def find_company_id(company_name: str) -> int:
    """Return the internal identifier of *company_name*.

    Args:
        company_name: Full legal company name (case-insensitive).

    Returns:
        Integer ``company_id`` matching the supplied company name.
    """

    return _find_company_id(company_name)


@_make_tool
def get_balance_sheet_statement_id(company_id: int, year: int) -> int:
    """Retrieve the balance-sheet *statement_id* for the given company and year.

    Args:
        company_id: Identifier obtained via ``find_company_id``.
        year: Fiscal year of interest (e.g. ``2007``).

    Returns:
        Integer ``statement_id`` of the desired balance sheet.
    """

    return _get_balance_sheet_statement_id(company_id, year)


@_make_tool
def get_statement_metric_value(statement_id: int, metric: str, basis: str = "pro_forma") -> float:
    """Fetch the numeric value (in billions USD) of *metric* for *statement_id*.

    Args:
        statement_id: ID from ``get_balance_sheet_statement_id``.
        metric: Canonical metric name or registered alias (e.g. "assets").
        basis: "reported" or "pro_forma" (default).

    Returns:
        Metric value expressed in billions of US dollars.
    """

    return _get_statement_metric_value(statement_id, metric, basis)


@_make_tool
def calculate_equity(assets: float, liabilities: float) -> float:
    """Compute shareholders’ equity.

    Args:
        assets: Assets in billions USD.
        liabilities: Liabilities in billions USD.

    Returns:
        Equity (assets minus liabilities) in billions USD.
    """

    return _calculate_equity(assets, liabilities)


# ---------------------------------------------------------------------------
# Additional exploratory helpers (not essential for optimal plan)
# ---------------------------------------------------------------------------

@_make_tool
def list_available_metrics(statement_id: int) -> List[str]:
    """List all metric names available for *statement_id*.

    Args:
        statement_id: Balance-sheet statement identifier.

    Returns:
        List of canonical metric names present for that statement.
    """

    return _list_available_metrics(statement_id)


@_make_tool
def get_reported_value(statement_id: int, metric: str) -> float:
    """Convenience wrapper to obtain the *reported* basis value for a metric.

    Args:
        statement_id: Balance-sheet statement identifier.
        metric: Metric name or alias.

    Returns:
        Reported value of the metric in billions USD.
    """

    return _get_reported_value(statement_id, metric)

# ---------------------------------------------------------------------------
# Aggregate the wrappers into the TOOLS list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    find_company_id,
    get_balance_sheet_statement_id,
    get_statement_metric_value,
    calculate_equity,
    list_available_metrics,
    get_reported_value,
]
