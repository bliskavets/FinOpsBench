from __future__ import annotations

"""tool_proxy.py – exposes smolagents *Tool* objects.

All helper functions defined in tools_augmented.py are wrapped with the
`@smolagents.tools.tool` decorator so that HuggingFace *smolagents* can build a
JSON schema for them.  IMPORTANT:  *smolagents* is strict – every argument in
the function signature must be documented in the docstring under an "Args:" 
section; otherwise an exception is raised at import time.  Hence the rather
verbose docstrings below.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (raw implementations)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_entity_id,
    get_entity_sector,
    get_financial_statement_id,
    list_statement_dates,
    get_line_item_amount_million,
    list_line_items,
    compute_debt_to_asset_ratio,
    list_supported_currencies,
    get_fx_rate,
)

###############################################################################
# Tool wrappers – every helper gets a *clean* docstring with full Args / Returns
###############################################################################


@_make_tool
def find_entity_id_tool(legal_name: str) -> int:
    """Return the internal numeric identifier of a legal entity.

    Args:
        legal_name: Exact legal name of the entity (for example ``"Juniperus"``).

    Returns:
        Integer primary key that uniquely identifies the entity in the database.
    """

    return find_entity_id(legal_name)


@_make_tool
def get_entity_sector_tool(legal_name: str) -> str:
    """Return the sector (e.g. *Technology*, *Reinsurance*) in which an entity operates.

    Args:
        legal_name: Exact legal name of the entity.

    Returns:
        The sector / industry name.
    """

    return get_entity_sector(legal_name)


@_make_tool
def get_financial_statement_id_tool(entity_id: int, statement_date: str) -> int:
    """Obtain the statement header id for a given entity on a specific date.

    Args:
        entity_id: Numeric identifier returned by ``find_entity_id``.
        statement_date: Statement date expressed as ``YYYY-MM-DD`` (ISO format).

    Returns:
        Integer primary key of the requested financial statement header.
    """

    return get_financial_statement_id(entity_id, statement_date)


@_make_tool
def list_statement_dates_tool(entity_id: int) -> List[str]:  # type: ignore[valid-type]
    """List *all* statement dates that are available for an entity.

    Args:
        entity_id: Numeric identifier of the entity.

    Returns:
        A list of ISO-formatted dates sorted in ascending order.
    """

    return list_statement_dates(entity_id)


@_make_tool
def get_line_item_amount_million_tool(statement_id: int, item_name: str) -> float:
    """Fetch the *amount_million* value of a particular line-item in a statement.

    Args:
        statement_id: Financial statement header id returned by
            ``get_financial_statement_id``.
        item_name: Name of the line item (case-insensitive), e.g. ``"Total Assets"``.

    Returns:
        Numeric amount expressed in millions of USD.
    """

    return get_line_item_amount_million(statement_id, item_name)


@_make_tool
def list_line_items_tool(statement_id: int) -> Dict[str, float]:  # type: ignore[valid-type]
    """Return *all* line-items contained in a financial statement.

    Args:
        statement_id: Financial statement header id.

    Returns:
        A dictionary mapping ``item_name`` → ``amount_million``.
    """

    return list_line_items(statement_id)


@_make_tool
def compute_debt_to_asset_ratio_tool(
    total_liabilities: float, total_assets: float, precision: int = 2
) -> float:
    """Compute the debt-to-asset ratio and round the result.

    Args:
        total_liabilities: Combined liabilities – units must match *total_assets*.
        total_assets: Combined assets.
        precision: Number of decimal places to round to (default **2**).

    Returns:
        Debt-to-asset ratio rounded to *precision* decimal places.
    """

    return compute_debt_to_asset_ratio(total_liabilities, total_assets, precision)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not strictly needed for the task
# ---------------------------------------------------------------------------


@_make_tool
def list_supported_currencies_tool() -> List[str]:  # type: ignore[valid-type]
    """List the distinct ISO currency codes present in the FX rates table.

    Args:
        None

    Returns:
        List of currency codes, e.g. ``["EUR", "GBP", "USD"]``.
    """

    return list_supported_currencies()


@_make_tool
def get_fx_rate_tool(fx_date: str, ccy: str) -> float:
    """Return the FX spot rate for a currency on a specific date.

    Args:
        fx_date: Date expressed as ``YYYY-MM-DD``.
        ccy: ISO currency code (for example ``"USD"``).

    Returns:
        Floating-point FX rate.
    """

    return get_fx_rate(fx_date, ccy)


# ---------------------------------------------------------------------------
# The list that agent_runner.py expects to import
# ---------------------------------------------------------------------------

TOOLS = [
    find_entity_id_tool,
    get_entity_sector_tool,
    get_financial_statement_id_tool,
    list_statement_dates_tool,
    get_line_item_amount_million_tool,
    list_line_items_tool,
    compute_debt_to_asset_ratio_tool,
    # The following two are decoy / supplementary tools that add noise
    list_supported_currencies_tool,
    get_fx_rate_tool,
]

__all__ = ["TOOLS"]