from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers contained in *tools_augmented.py* as
smolagents-compatible tools so that ``agent_runner.py`` can import them via
``from tool_proxy import TOOLS``.

Each wrapper function:
1. Is decorated with ``@_make_tool`` (an alias for ``smolagents.tools.tool``),
   which registers it as a callable tool for the LLM.
2. Has a complete docstring that enumerates *all* parameters – a requirement
   for smolagents to auto-generate the JSON schema sent to the model.

The set of exported tools mirrors exactly what the reference `agent.py` makes
available, thereby guaranteeing functional parity.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying (non-decorated) domain helpers -----------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_subsidiaries_in_region,
    get_statutory_capital_surplus_for_subsidiary,
    get_statutory_net_income_for_subsidiary,
    compute_income_to_capital_ratio,
    # --- Decoys -----------------------------------------------------------
    get_currency_rate,
    convert_usd_to_currency,
    get_regulatory_buffer_for_subsidiary,
)

# ---------------------------------------------------------------------------
# Core tools required to answer the task ------------------------------------
# ---------------------------------------------------------------------------

@_make_tool
def list_subsidiaries_in_region_tool(region: str) -> List[str]:
    """Return the names of all subsidiaries that belong to *region*.

    Args:
        region: Geographic region string (e.g., "Bermuda", "US").

    Returns:
        Alphabetically-sorted list containing every subsidiary whose
        ``region`` matches the supplied argument.
    """
    return list_subsidiaries_in_region(region)


@_make_tool
def get_statutory_capital_surplus_for_subsidiary_tool(subsidiary_name: str, year: int) -> float:
    """Fetch the statutory *capital & surplus* figure for a subsidiary.

    Args:
        subsidiary_name: Exact legal name of the subsidiary (as stored in the
            database).
        year: Fiscal year (e.g., 2009).

    Returns:
        Capital & surplus expressed in **millions of USD** for the specified
        subsidiary and year.
    """
    return get_statutory_capital_surplus_for_subsidiary(subsidiary_name, year)


@_make_tool
def get_statutory_net_income_for_subsidiary_tool(subsidiary_name: str, year: int) -> float:
    """Fetch the statutory *net income* figure for a subsidiary.

    Args:
        subsidiary_name: Exact legal name of the subsidiary.
        year: Fiscal year (e.g., 2009).

    Returns:
        Net income in **millions of USD** for the specified subsidiary and year.
    """
    return get_statutory_net_income_for_subsidiary(subsidiary_name, year)


@_make_tool
def compute_income_to_capital_ratio_tool(
    net_income_total: float,
    capital_total: float,
    as_string: bool = True,
) -> str:
    """Compute the income-to-capital ratio.

    Args:
        net_income_total: Aggregated net income (*millions USD*) – numerator.
        capital_total: Aggregated capital & surplus (*millions USD*) – denominator.
        as_string: If ``True`` (default) returns formatted percentage string; if
            ``False`` returns the raw float value.

    Returns:
        Either a string like "26.6%" or a raw float, depending on
        ``as_string``.
    """
    return compute_income_to_capital_ratio(net_income_total, capital_total, as_string=as_string)

# ---------------------------------------------------------------------------
# Supplementary / decoy tools (not necessary for the optimal plan) ----------
# ---------------------------------------------------------------------------

@_make_tool
def get_currency_rate_tool(year: int, currency: str) -> float:
    """Retrieve the USD conversion rate for ``currency`` in ``year`` (decoy).

    Args:
        year: Calendar year (e.g., 2009).
        currency: ISO currency code (e.g., "EUR").

    Returns:
        The amount of *local currency* that equals **1 USD** for the specified
        year.
    """
    return get_currency_rate(year, currency)


@_make_tool
def convert_usd_to_currency_tool(amount_usd: float, year: int, currency: str) -> float:
    """Convert a USD amount into the target currency (decoy).

    Args:
        amount_usd: Monetary amount expressed in USD.
        year: Calendar year (used to pick the FX rate).
        currency: ISO currency code of the target currency.

    Returns:
        Equivalent amount in the chosen currency.
    """
    return convert_usd_to_currency(amount_usd, year, currency)


@_make_tool
def get_regulatory_buffer_for_subsidiary_tool(subsidiary_name: str, year: int) -> Dict[str, float]:
    """Return solvency-buffer requirements for a subsidiary (decoy).

    Args:
        subsidiary_name: Legal name of the subsidiary.
        year: Fiscal year.

    Returns:
        Dictionary with keys ``required_pct`` and ``buffer_amt``.
    """
    return get_regulatory_buffer_for_subsidiary(subsidiary_name, year)

# ---------------------------------------------------------------------------
# Public export: the list consumed by *agent_runner.py* ----------------------
# ---------------------------------------------------------------------------

TOOLS = [
    # Core
    list_subsidiaries_in_region_tool,
    get_statutory_capital_surplus_for_subsidiary_tool,
    get_statutory_net_income_for_subsidiary_tool,
    compute_income_to_capital_ratio_tool,
    # Decoys
    get_currency_rate_tool,
    convert_usd_to_currency_tool,
    get_regulatory_buffer_for_subsidiary_tool,
]
