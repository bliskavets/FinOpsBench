from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the **domain-specific python functions** implemented in
``tools_augmented.py`` as *smolagents* tools so that they can be called by
``agent_runner.py`` (or any other client that relies on the smolagents
Tool-calling infrastructure).

For each underlying function we create a very thin wrapper decorated with
``@tool`` (aliased below as ``_make_tool``).  The wrapper’s only job is to
forward the call – it introduces **no** additional logic – but it *must* have
an explicit docstring so that *smolagents* can auto-generate the JSON schema
required for tool calls.
"""

from typing import Dict, List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_category_id,
    get_total_amount_for_category_id,
    get_total_amount,
    list_term_buckets_for_category,
    compute_percentage_part_of_total,
    list_all_obligation_categories,
    get_market_risk_metrics_for_date,
    get_today_market_risk_snapshot,
)

################################################################################
# Core contractual-obligation tools (needed for the optimal reasoning path)    #
################################################################################

@_make_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Return the internal numeric identifier for a contractual-obligation category.

    Args:
        category_name: Exact name of the obligation category
            (e.g. "long-term debt").

    Returns:
        Surrogate key stored in ``obligation_categories.id`` corresponding to
        *category_name*.
    """
    return get_category_id(category_name)


@_make_tool
def get_total_amount_for_category_id_tool(category_id: int) -> float:  # noqa: D401
    """Return the *total_amount* (in millions USD) for a given category id.

    Args:
        category_id: Identifier obtained via :pyfunc:`get_category_id`.

    Returns:
        Total obligation amount (millions USD) recorded in
        ``obligations_summary`` for *category_id*.
    """
    return get_total_amount_for_category_id(category_id)


@_make_tool
def get_total_amount_tool(category_name: str) -> float:  # noqa: D401
    """Convenience helper that returns the total amount for *category_name*.

    Args:
        category_name: Obligation category whose total amount is requested.

    Returns:
        Total amount (millions USD) for *category_name* as stored in
        ``obligations_summary``.
    """
    return get_total_amount(category_name)


@_make_tool
def list_term_buckets_for_category_tool(category_name: str) -> Dict[str, float]:  # noqa: D401
    """Return the maturity-bucket breakdown for the given category.

    Args:
        category_name: Obligation category of interest.

    Returns:
        Mapping ``{term_bucket: amount_in_millions}`` representing the split of
        the category’s total across term buckets.
    """
    return list_term_buckets_for_category(category_name)


@_make_tool
def compute_percentage_part_of_total_tool(part: float, total: float) -> str:  # noqa: D401
    """Compute what percentage *part* represents of *total*.

    Args:
        part: Numerator value (e.g. amount for long-term debt).
        total: Denominator value (e.g. grand total of obligations).

    Returns:
        Percentage formatted with one decimal place and a trailing "%"
        sign – e.g. ``"71.9%"``.
    """
    return compute_percentage_part_of_total(part, total)

################################################################################
# Supplementary / distraction tools – not strictly needed for the answer      #
################################################################################

@_make_tool
def list_all_obligation_categories_tool() -> List[str]:  # noqa: D401
    """Return all contractual-obligation category names present in the DB.

    Returns:
        Alphabetically-sorted list of obligation category names.
    """
    return list_all_obligation_categories()


@_make_tool
def get_market_risk_metrics_for_date_tool(target_date: str) -> List[Tuple[str, float]]:  # noqa: D401
    """Return market-risk metrics (noise data) for a specific date.

    Args:
        target_date: ISO-formatted date string ``YYYY-MM-DD``.

    Returns:
        List of tuples ``(metric_name, metric_value)`` captured on
        *target_date*.
    """
    return get_market_risk_metrics_for_date(target_date)


@_make_tool
def get_today_market_risk_snapshot_tool() -> List[Tuple[str, float]]:  # noqa: D401
    """Return the most recent market-risk metrics snapshot (noise data).

    Returns:
        List of tuples ``(metric_name, metric_value)`` representing today’s
        market-risk metrics.
    """
    return get_today_market_risk_snapshot()

################################################################################
# Public: list of tools consumed by agent_runner.py                            #
################################################################################

TOOLS = [
    get_category_id_tool,
    get_total_amount_for_category_id_tool,
    get_total_amount_tool,
    list_term_buckets_for_category_tool,
    compute_percentage_part_of_total_tool,
    list_all_obligation_categories_tool,
    get_market_risk_metrics_for_date_tool,
    get_today_market_risk_snapshot_tool,
]
