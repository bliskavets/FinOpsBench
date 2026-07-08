from __future__ import annotations

"""tool_proxy.py

This module exposes the *exact* same high-level helper functions that are
present in ``tools_augmented.py`` as callable tools for **smolagents**.

Each helper is wrapped with the ``@_make_tool`` decorator so that
``agent_runner.py`` can simply do::

    from tool_proxy import TOOLS

and obtain a list of ready-to-use tool objects.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_firms,
    get_firm_id,
    list_conduits,
    count_conduits,
    get_latest_year_with_metric,
    get_reported_metric,
    count_self_sponsored_multi_seller_conduits,
    get_reported_assets,
)

################################################################################
# Wrapper functions – identical signature, enriched docstrings for JSON schema
################################################################################


@_make_tool
def list_firms_tool() -> List[Tuple[int, str]]:  # type: ignore[type-var]
    """Return information on every firm stored in the database.

    Returns:
        List[Tuple[int, str]]: ``[(firm_id, firm_name), …]``
    """

    return list_firms()


@_make_tool
def get_firm_id_tool(firm_name: str) -> int:
    """Return the unique identifier for *firm_name*.

    Args:
        firm_name (str): Exact, case-sensitive firm name.

    Returns:
        int: Primary-key value of the firm.
    """

    return get_firm_id(firm_name)


@_make_tool
def list_conduits_tool(
    firm_id: int,
    sponsor_type: Optional[str] = None,
    conduit_type: Optional[str] = None,
) -> List[Tuple[int, str, str]]:  # type: ignore[type-var]
    """List conduits belonging to *firm_id* with optional filters.

    Args:
        firm_id (int): Firm identifier.
        sponsor_type (str, optional): ``"self"`` or ``"third-party"``.
        conduit_type (str, optional): e.g. ``"multi-seller"``.

    Returns:
        List[Tuple[int, str, str]]: ``[(conduit_id, conduit_name, sponsor_type), …]``
    """

    return list_conduits(firm_id, sponsor_type=sponsor_type, conduit_type=conduit_type)


@_make_tool
def count_conduits_tool(
    firm_id: int,
    sponsor_type: Optional[str] = None,
    conduit_type: Optional[str] = None,
) -> int:
    """Count conduits satisfying the specified filters.

    Args:
        firm_id (int): Firm identifier.
        sponsor_type (str, optional): Sponsorship filter.
        conduit_type (str, optional): Conduit-type filter.

    Returns:
        int: Number of matching conduits.
    """

    return count_conduits(firm_id, sponsor_type=sponsor_type, conduit_type=conduit_type)


@_make_tool
def get_latest_year_with_metric_tool(firm_id: int, metric_name: str) -> int:
    """Return the most recent fiscal year for which *metric_name* exists.

    Args:
        firm_id (int): Firm identifier.
        metric_name (str): Metric label (e.g. ``"assets"``).

    Returns:
        int: Latest fiscal year containing the metric.
    """

    return get_latest_year_with_metric(firm_id, metric_name)


@_make_tool
def get_reported_metric_tool(
    firm_id: int,
    metric_name: str,
    year: Optional[int] = None,
    reported: bool = True,
) -> float:
    """Retrieve a numeric metric value (reported or pro-forma).

    Args:
        firm_id (int): Firm identifier.
        metric_name (str): Metric name.
        year (int, optional): Fiscal year; if *None* the latest year is used.
        reported (bool): ``True`` → reported, ``False`` → pro-forma.

    Returns:
        float: Metric amount (billions).
    """

    return get_reported_metric(firm_id, metric_name, year, reported=reported)


@_make_tool
def count_self_sponsored_multi_seller_conduits_tool(firm_id: int) -> int:
    """Return the number of self-sponsored multi-seller conduits for *firm_id*.

    Args:
        firm_id (int): Firm identifier.

    Returns:
        int: Count of qualifying conduits.
    """

    return count_self_sponsored_multi_seller_conduits(firm_id)


@_make_tool
def get_reported_assets_tool(firm_id: int, year: Optional[int] = None) -> float:
    """Return the firm's reported total assets (in billions).

    Args:
        firm_id (int): Firm identifier.
        year (int, optional): Fiscal year. If *None* the latest year is used.

    Returns:
        float: Reported assets.
    """

    return get_reported_assets(firm_id, year)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_firms_tool,
    get_firm_id_tool,
    list_conduits_tool,
    count_conduits_tool,
    get_latest_year_with_metric_tool,
    get_reported_metric_tool,
    count_self_sponsored_multi_seller_conduits_tool,
    get_reported_assets_tool,
]
