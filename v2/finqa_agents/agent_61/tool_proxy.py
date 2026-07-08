from __future__ import annotations

"""tool_proxy.py – exposes the finance-domain functions as *smolagents* tools.

The *agent_runner.py* script imports the variable ``TOOLS`` from this module
and feeds it to a ``ToolCallingAgent``.  Each entry in ``TOOLS`` therefore has
to be a callable that is decorated with ``@smolagents.tools.tool`` so the
framework can extract a proper JSON schema for parameter validation / tool
calling.

The underlying business-logic lives in *tools_augmented.py* – we merely wrap
those functions here.
"""

from typing import List, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – smolagents present in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives that actually hit the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_component_codes,
    get_component_name,
    get_component_balance_billion,
    get_component_share_percent,
    compute_total_portfolio,
    get_snapshot_total_via_sum,
    get_top_components_by_share,
)

###############################################################################
# Wrappers – every function below is a *tool* for the LLM agent
###############################################################################


@_make_tool
def list_component_codes_tool() -> List[str]:
    """Return **all** component codes that make up the loan portfolio.

    Returns:
        List[str]: e.g. ``["AUTO", "CC", "HELOC", ...]``
    """

    return list_component_codes()


@_make_tool
def get_component_name_tool(component_code: str) -> str:
    """Translate a loan-component *code* into its descriptive name.

    Args:
        component_code: Short code like ``"HELOC"``.

    Returns:
        The human-readable component name.
    """

    return get_component_name(component_code)


@_make_tool
def get_component_balance_billion_tool(snapshot_date: str, component_code: str) -> float:
    """Outstanding balance for a component on a given date.

    Args:
        snapshot_date: ISO date ``YYYY-MM-DD`` (e.g. ``"2014-12-31"``).
        component_code: Component code to look up.

    Returns:
        Balance in **billions** of USD.
    """

    return get_component_balance_billion(snapshot_date, component_code)


@_make_tool
def get_component_share_percent_tool(snapshot_date: str, component_code: str) -> float:
    """Percentage share that a component represents of the total portfolio.

    Args:
        snapshot_date: ISO date (``YYYY-MM-DD``).
        component_code: Component code.

    Returns:
        Share percentage (0–100).
    """

    return get_component_share_percent(snapshot_date, component_code)


@_make_tool
def compute_total_portfolio_tool(balance_billion: float, share_percent: float) -> float:
    """Compute total portfolio size from one component's balance & share.

    Args:
        balance_billion: Balance in billions of USD.
        share_percent: What percentage of the total the balance represents.

    Returns:
        Total portfolio size in billions of USD.
    """

    return compute_total_portfolio(balance_billion, share_percent)


@_make_tool
def get_snapshot_total_via_sum_tool(snapshot_date: str) -> float:
    """Return total portfolio size by summing balances of *all* components.

    Args:
        snapshot_date: ISO date ``YYYY-MM-DD``.

    Returns:
        Total size in billions of USD.
    """

    return get_snapshot_total_via_sum(snapshot_date)


@_make_tool
def get_top_components_by_share_tool(snapshot_date: str, top_n: int = 3) -> List[Tuple[str, float]]:
    """Return the *top_n* components sorted by share percentage (descending).

    Args:
        snapshot_date: ISO date ``YYYY-MM-DD``.
        top_n: Number of components to return. Default is 3.

    Returns:
        List of tuples ``[(component_code, share_percent), ...]``.
    """

    return get_top_components_by_share(snapshot_date, top_n)


# ---------------------------------------------------------------------------
# Public export consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_component_codes_tool,
    get_component_name_tool,
    get_component_balance_billion_tool,
    get_component_share_percent_tool,
    compute_total_portfolio_tool,
    get_snapshot_total_via_sum_tool,
    get_top_components_by_share_tool,
]
