from __future__ import annotations
"""tool_proxy.py
=================
This module exposes the helper-functions defined in *tools_augmented.py* as
*smolagents* compatible **tools**.  Each wrapper does nothing more than call
through to the underlying implementation, but – crucially – it adds the
`@_make_tool` decorator **and** a complete Google-style docstring so that
`smolagents` can derive an adequate JSON schema for every argument and return
value.

The agent_runner.py script simply imports the list `TOOLS` defined at the end
of this file and hands it to a `ToolCallingAgent` instance.
"""

from typing import List, Dict, Any, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Business-logic functions (real work happens in *tools_augmented.py*)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies_by_keyword,
    get_company_id,
    list_share_classes_for_company,
    get_share_class_id,
    get_authorised_shares,
    get_par_value,
    compute_total_par_value,
    # Distraction / noise – not needed for the optimal chain
    get_latest_market_price,
)

###############################################################################
#                           🛠️  Tool wrappers                                #
###############################################################################


@_make_tool
def search_companies_by_keyword_tool(keyword: str) -> List[str]:  # type: ignore[list-item]
    """Return every company name that contains *keyword*.

    Args:
        keyword: Sub-string to look for inside company names (case-insensitive),
            e.g. ``"Skyworks"``.

    Returns:
        A list with all matching company names.  The list is empty when no
        company contains the supplied keyword.
    """

    return search_companies_by_keyword(keyword)


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a company name to its internal numeric identifier.

    Args:
        company_name: **Exact** legal name of the company, as returned by
            :pyfunc:`search_companies_by_keyword_tool`.

    Returns:
        The integer primary-key (``company_id``) used inside the database.
    """

    return get_company_id(company_name)


@_make_tool
def list_share_classes_for_company_tool(company_id: int) -> List[Dict[str, Any]]:  # type: ignore[list-item]
    """List every share class that belongs to a company.

    Args:
        company_id: Numeric identifier obtained from
            :pyfunc:`get_company_id_tool`.

    Returns:
        A list of dictionaries – one per share class – with the keys::

            {
                "share_class_id": int,
                "class_symbol"  : str,
                "share_type"   : str,  # e.g. "common", "preferred"
            }
    """

    return list_share_classes_for_company(company_id)


@_make_tool
def get_share_class_id_tool(company_id: int, share_type: str) -> int:
    """Return the share-class ID for the specified *share_type*.

    Args:
        company_id: Numeric company identifier.
        share_type: Textual share type, e.g. ``"common"`` or ``"preferred"``.

    Returns:
        The integer ``share_class_id`` matching the given parameters.
    """

    return get_share_class_id(company_id, share_type)


@_make_tool
def get_authorised_shares_tool(share_class_id: int) -> int:
    """Fetch the authorised share count for a given share class.

    Args:
        share_class_id: Identifier for the share class of interest.

    Returns:
        The number of shares the company is authorised to issue for that
        class.
    """

    return get_authorised_shares(share_class_id)


@_make_tool
def get_par_value_tool(share_class_id: int) -> Optional[float]:
    """Retrieve the current par value per share.

    Args:
        share_class_id: Identifier of the share class obtained from
            :pyfunc:`get_share_class_id_tool`.

    Returns:
        The par value **in USD** as a float, or ``None`` when the stock is
        no-par.
    """

    return get_par_value(share_class_id)


@_make_tool
def compute_total_par_value_tool(share_count: int, par_value: float) -> int:
    """Compute the aggregate par value for a block of shares.

    Args:
        share_count: Number of shares.
        par_value:   Par value **per share** in USD.

    Returns:
        ``share_count × par_value`` rounded to the nearest whole dollar.
    """

    return compute_total_par_value(share_count, par_value)


# ---------------------------------------------------------------------------
#  Distraction / noise tool                                                   
# ---------------------------------------------------------------------------

@_make_tool
def get_latest_market_price_tool(company_name: str) -> float:
    """Return the latest (synthetic) market price for the company’s stock.

    Args:
        company_name: Exact legal name of the company.

    Returns:
        The most recent closing price in USD.  *This tool is not required to
        answer the assignment question; it exists purely as a decoy.*
    """

    return get_latest_market_price(company_name)


###############################################################################
#                      Public list consumed by *agent_runner*                #
###############################################################################

TOOLS = [
    search_companies_by_keyword_tool,
    get_company_id_tool,
    list_share_classes_for_company_tool,
    get_share_class_id_tool,
    get_authorised_shares_tool,
    get_par_value_tool,
    compute_total_par_value_tool,
    # Decoy tool (kept last to hint its irrelevance)
    get_latest_market_price_tool,
]
