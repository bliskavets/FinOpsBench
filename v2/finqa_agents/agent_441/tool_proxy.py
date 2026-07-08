from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin adapter layer so that the *smolagents* evaluation harness can discover
and call the underlying domain-specific helper functions defined in
`tools_augmented.py`.

For every public helper in `tools_augmented.py` we expose a *smolagents* Tool
by simply re-exporting the python call under a different name and decorating
it with `@_make_tool`.

The wrapped functions keep exactly the same run-time behaviour – we only add
rich doc-strings so that the LLM can read the contract for every tool.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-export underlying helpers from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_canonical_metrics,
    list_aliases_for_metric,
    search_canonical_metrics_by_keyword,
    list_years_for_metric,
    get_metric_amount_for_year,
    list_asset_classes,
    get_securitization_summary,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################

@_make_tool
def list_canonical_metrics_tool() -> List[str]:
    """Return all canonical metric identifiers stored in the finance DB.

    Returns:
        list[str]: Each entry is a unique metric name such as
        "cash_flows_on_retained_interests".
    """
    return list_canonical_metrics()


@_make_tool
def list_aliases_for_metric_tool(metric_name: str) -> List[str]:
    """List every textual alias that maps to *metric_name*.

    Args:
        metric_name (str): The canonical metric identifier whose aliases you
            would like to retrieve.

    Returns:
        list[str]: Zero or more alias strings for *metric_name*.
    """
    return list_aliases_for_metric(metric_name)


@_make_tool
def search_canonical_metrics_by_keyword_tool(keyword: str) -> List[str]:
    """Fuzzy-search canonical metric names that contain *keyword*.

    Args:
        keyword (str): Case-insensitive substring to look for.

    Returns:
        list[str]: Canonical metric identifiers containing *keyword*.
    """
    return search_canonical_metrics_by_keyword(keyword)


@_make_tool
def list_years_for_metric_tool(metric_name: str) -> List[int]:
    """Return the fiscal years that have data for *metric_name*.

    Args:
        metric_name (str): Canonical metric identifier.

    Returns:
        list[int]: Years available, sorted newest first.
    """
    return list_years_for_metric(metric_name)


@_make_tool
def get_metric_amount_for_year_tool(metric_name: str, year: int) -> Optional[int]:
    """Fetch the amount (in millions) for (*metric_name*, *year*).

    Args:
        metric_name (str): Canonical metric identifier.
        year (int): Fiscal year, e.g. 2013.

    Returns:
        int | None: Amount in millions if present; otherwise *None*.
    """
    return get_metric_amount_for_year(metric_name, year)


# ------------------------------- Distraction tools ---------------------------

@_make_tool
def list_asset_classes_tool() -> List[str]:
    """Return every asset class present in the database.

    Returns:
        list[str]: Asset class identifiers such as "auto_loans".
    """
    return list_asset_classes()


@_make_tool
def get_securitization_summary_tool(asset_name: str, year: int) -> Optional[int]:
    """Return the securitization amount for an *asset_name*/*year* pair.

    Args:
        asset_name (str): Name of the asset class.
        year (int): Fiscal year.

    Returns:
        int | None: Amount in millions if present; otherwise *None*.
    """
    return get_securitization_summary(asset_name, year)

###############################################################################
# Public export – the agent_runner.py expects a list named `TOOLS`             #
###############################################################################

TOOLS = [
    list_canonical_metrics_tool,
    list_aliases_for_metric_tool,
    search_canonical_metrics_by_keyword_tool,
    list_years_for_metric_tool,
    get_metric_amount_for_year_tool,
    list_asset_classes_tool,
    get_securitization_summary_tool,
]
