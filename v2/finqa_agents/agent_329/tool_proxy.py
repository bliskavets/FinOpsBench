from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the *exact* same set of helper functions that exist in
``tools_augmented.py`` – but wrapped with the ``@_make_tool`` decorator so
that HuggingFace’s *smolagents* library can introspect them and generate the
JSON schemas required for tool-calling.

A list called ``TOOLS`` is provided at the bottom and imported by
``agent_runner.py``.
"""

from typing import List

from tools_augmented import (
    list_cross_border_components,
    get_component_amount,
    get_metric_value,
    get_domestic_assets,
    get_credit_rating,
    get_tier1_capital_ratio,
)

# ---------------------------------------------------------------------------
# Import the decorator that registers functions as smolagents tools.  Fallback
# to a no-op decorator when smolagents is not present so that local / CI runs
# without the package do not break.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – makes the file import-safe

    def _make_tool(fn):  # type: ignore
        """Fallback that simply returns the original function unchanged."""

        return fn


# ---------------------------------------------------------------------------
# Wrapped tool functions
# ---------------------------------------------------------------------------


@_make_tool
def list_cross_border_components_tool(year: int) -> List[str]:
    """Return all component names that make up cross-border outstandings for
    the specified fiscal *year*.

    Args:
        year: Fiscal year (e.g. 2008).
    Returns:
        Sorted list of component identifiers (strings).
    """

    return list_cross_border_components(year)


@_make_tool
def get_component_amount_tool(year: int, component: str) -> float:
    """Return the dollar amount (in millions) for a single cross-border
    *component* in the given *year*.

    Args:
        year: Fiscal year (e.g. 2008).
        component: Component name (e.g. "deposits_with_banks").
    Returns:
        Amount expressed in millions of USD.
    """

    return get_component_amount(year, component)


@_make_tool
def get_metric_value_tool(year: int, metric: str) -> float:
    """Fetch the numeric value of a financial *metric* for the supplied year.

    Args:
        year: Fiscal year (e.g. 2008).
        metric: Metric identifier such as
            "cross_border_to_total_assets_pct" or "tier1_capital_ratio".
    Returns:
        Metric value (float).
    """

    return get_metric_value(year, metric)


# ---------------------------------------------------------------------------
# Supplemental / distraction tools – not strictly necessary for the optimal
# reasoning path but exposed for completeness.
# ---------------------------------------------------------------------------


@_make_tool
def get_domestic_assets_tool(year: int) -> float:
    """Return total *domestic* assets (in millions USD) for the given year.

    Args:
        year: Fiscal year.
    Returns:
        Domestic assets (float, millions USD).
    """

    return get_domestic_assets(year)


@_make_tool
def get_credit_rating_tool(agency: str, year: int) -> str:
    """Return the credit rating issued by *agency* for the provided *year*.

    Args:
        agency: Rating-agency name (e.g. "S&P").
        year: Fiscal year.
    Returns:
        Credit-rating string (e.g. "AA-").
    """

    return get_credit_rating(agency, year)


@_make_tool
def get_tier1_capital_ratio_tool(year: int) -> float:
    """Return the Tier-1 capital ratio (percentage) for a fiscal year.

    Args:
        year: Fiscal year.
    Returns:
        Tier-1 capital ratio expressed as a percentage (float).
    """

    return get_tier1_capital_ratio(year)


# ---------------------------------------------------------------------------
# List bundled for easy import by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_cross_border_components_tool,
    get_component_amount_tool,
    get_metric_value_tool,
    get_domestic_assets_tool,
    get_credit_rating_tool,
    get_tier1_capital_ratio_tool,
]
