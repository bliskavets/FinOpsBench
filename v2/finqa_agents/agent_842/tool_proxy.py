from __future__ import annotations

"""tool_proxy.py

This file provides *smolagents*-compatible wrappers around all public helper
functions defined in `tools_augmented.py`.  The wrapped versions are exposed
via the global `TOOLS` list which is imported by `agent_runner.py`.

Each wrapper is decorated with `@_make_tool` so that the *smolagents* runtime
can recognise, validate and (at inference-time) automatically call the
underlying Python function when the language model decides to use a tool.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (pure, read-only)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_categories,
    get_category_id,
    get_total_amount_by_category_id,
    get_global_financial_metric,
    get_fx_rate,  # distraction
    get_obligation_breakdown_by_period,  # distraction
)

###############################################################################
#                            Wrapper definitions                              #
###############################################################################


@_make_tool
def list_obligation_categories_tool(include_total: bool = False) -> List[str]:
    """Return a sorted list of obligation category names.

    Args:
        include_total: When *True* the aggregate category ``total`` is also
            returned.  Defaults to *False*.

    Returns:
        Sorted list of obligation category names.
    """

    return list_obligation_categories(include_total=include_total)


@_make_tool
def get_category_id_tool(category_name: str) -> Optional[int]:  # type: ignore[valid-type]
    """Translate *category_name* to its internal numeric identifier.

    Args:
        category_name: Exact category name (e.g. ``"purchase_obligations"``).

    Returns:
        Integer id or ``None`` if the name is unknown.
    """

    return get_category_id(category_name)


@_make_tool
def get_total_amount_by_category_id_tool(category_id: int) -> Optional[float]:  # type: ignore[valid-type]
    """Return the total contractual-obligation amount for *category_id*.

    Args:
        category_id: Numeric id obtained from ``get_category_id_tool``.

    Returns:
        Amount in *millions of USD* or ``None`` if the id is invalid.
    """

    return get_total_amount_by_category_id(category_id)


@_make_tool
def get_global_financial_metric_tool(metric_name: str) -> Optional[float]:  # type: ignore[valid-type]
    """Fetch a company-level metric stored in the database.

    Args:
        metric_name: Metric name (e.g. ``"contractual_obligations_total"``).

    Returns:
        Metric value (*millions of USD*) or ``None`` if not found.
    """

    return get_global_financial_metric(metric_name)


# ---------------------------------------------------------------------------
# Distraction / supplementary tools – not required for the optimal solution
# ---------------------------------------------------------------------------


@_make_tool
def get_fx_rate_tool(ccy: str) -> Optional[float]:  # type: ignore[valid-type]
    """Return the spot FX rate (currency → USD) for *ccy*.

    Args:
        ccy: ISO currency code (e.g. ``"EUR"``).

    Returns:
        FX rate or ``None`` if the currency is not present.
    """

    return get_fx_rate(ccy)


@_make_tool
def get_obligation_breakdown_by_period_tool(category_name: str) -> List[Tuple[str, float]]:
    """Return the period-by-period breakdown for *category_name*.

    Args:
        category_name: Obligation category label.

    Returns:
        List of ``(period_label, amount)`` tuples.  Empty list if not found.
    """

    return get_obligation_breakdown_by_period(category_name)

###############################################################################
# Public tool registry – imported by `agent_runner.py`                         #
###############################################################################

TOOLS = [
    list_obligation_categories_tool,
    get_category_id_tool,
    get_total_amount_by_category_id_tool,
    get_global_financial_metric_tool,
    # distraction tools
    get_fx_rate_tool,
    get_obligation_breakdown_by_period_tool,
]

__all__ = ["TOOLS"]