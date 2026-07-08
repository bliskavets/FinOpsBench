from __future__ import annotations

"""tool_proxy.py – expose the helpers from ``tools_augmented.py`` as
*smolagents* compatible tools.

`agent_runner.py` expects this module to define a list named **TOOLS** that
contains every decorated tool function an agent is allowed to call.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-helper imports (raw functions that actually talk to the SQLite DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_revenue_sources,
    get_revenue_amount,
    list_investments_by_type,
    get_investment_gain,
    get_investment_name,
    get_all_investment_types,
)

###############################################################################
# Wrap helpers with @_make_tool so *smolagents* can auto-generate JSON schema #
###############################################################################


@_make_tool
def list_revenue_sources_tool(year: int) -> List[str]:
    """Return all revenue-source labels recorded for the given fiscal year.

    Args:
        year: Fiscal year (e.g., ``2017``).

    Returns:
        A list of source-label strings present in the
        ``equity_revenue_breakdown`` table for *year*.
    """

    return list_revenue_sources(year)


@_make_tool
def get_revenue_amount_tool(year: int, source: str) -> float:
    """Return the amount (in **billions USD**) for a *(year, source)* pair.

    Args:
        year: Fiscal year (e.g., ``2017``).
        source: Revenue-source label (e.g.,
            ``"net_revenues_from_equity_securities"``).

    Returns:
        Numeric amount expressed in billions of USD.
    """

    return get_revenue_amount(year, source)


@_make_tool
def list_investments_by_type_tool(investment_type: str) -> List[int]:
    """Return IDs of all investments that fall under *investment_type*.

    Args:
        investment_type: Investment category string
            (e.g., ``"private_equity"``).

    Returns:
        A list of ``investment_id`` integers that match the requested type.
    """

    return list_investments_by_type(investment_type)


@_make_tool
def get_investment_gain_tool(investment_id: int, year: int) -> float:
    """Return the gain or loss (in billions USD) for a specific investment.

    Args:
        investment_id: Identifier of the investment entity.
        year: Fiscal year for which the gain/loss is requested.

    Returns:
        Gain (positive) or loss (negative) expressed in billions of USD.
    """

    return get_investment_gain(investment_id, year)


@_make_tool
def get_investment_name_tool(investment_id: int) -> str:
    """Return the human-readable *name* associated with an *investment_id*.

    Args:
        investment_id: Identifier of the investment entity.

    Returns:
        The investment's descriptive name.
    """

    return get_investment_name(investment_id)


@_make_tool
def get_all_investment_types_tool() -> List[str]:
    """Return every distinct investment type present in the database.

    Args:
        None

    Returns:
        A list of investment-type strings (e.g., ``["private_equity", "debt"]``).
    """

    return get_all_investment_types()

# ---------------------------------------------------------------------------
# Public list that *agent_runner.py* imports
# ---------------------------------------------------------------------------

TOOLS = [
    list_revenue_sources_tool,
    get_revenue_amount_tool,
    list_investments_by_type_tool,
    get_investment_gain_tool,
    get_investment_name_tool,
    get_all_investment_types_tool,
]
