from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin *adapter* that exposes the domain-specific helper functions defined in
``tools_augmented.py`` as *smolagents*-compatible tools.  The list named
``TOOLS`` is imported by ``agent_runner.py`` and therefore represents the sole
public surface that the LLM agent can invoke while reasoning about the
financial scenario.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helper functions that actually hit the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_company_names,
    get_company_name,
    get_valuation_method_id,
    get_inventory_balance,
    get_lifo_adjustment_amount,
    list_supported_valuation_methods,
)

###############################################################################
#                         Wrap helpers as smolagents Tools                   #
###############################################################################


@_make_tool
def search_company_names_tool(keyword: str) -> List[int]:
    """Return company-IDs whose names contain *keyword* (case-insensitive).

    Args:
        keyword: Substring to search for within company names.

    Returns:
        A list of integer ``company_id`` values.  Empty if nothing matches.
    """

    return search_company_names(keyword)


@_make_tool
def get_company_name_tool(company_id: int) -> str:
    """Resolve a ``company_id`` to its exact legal name.

    Args:
        company_id: Identifier obtained via ``search_company_names_tool``.

    Returns:
        The full company name.
    """

    return get_company_name(company_id)


@_make_tool
def get_valuation_method_id_tool(method_name: str) -> int:
    """Translate a valuation-method label (e.g., "FIFO") to its DB ID.

    Args:
        method_name: Valuation method label such as ``"FIFO"`` or ``"LIFO"``.

    Returns:
        Integer identifier used in the database for the supplied label.
    """

    return get_valuation_method_id(method_name)


@_make_tool
def get_inventory_balance_tool(company_id: int, year: int, method_id: int) -> int:
    """Fetch an inventory balance (in thousands of USD).

    Args:
        company_id: Company identifier.
        year: Fiscal year (e.g., 2005).
        method_id: Valuation-method identifier (from
            ``get_valuation_method_id_tool``).

    Returns:
        Inventory balance in *thousands* of USD.
    """

    return get_inventory_balance(company_id, year, method_id)


# ------------------------------ Optional / Decoy ----------------------------


@_make_tool
def get_lifo_adjustment_amount_tool(company_id: int, year: int) -> Optional[int]:
    """(Decoy) Return raw LIFO adjustment amount (LIFO − FIFO).

    Args:
        company_id: Company identifier.
        year: Fiscal year.

    Returns:
        Difference in thousands of USD or ``None`` if unavailable.  Note: this
        is *not* the percentage requested in the task – it is provided only as
        a potential distraction.
    """

    return get_lifo_adjustment_amount(company_id, year)


@_make_tool
def list_supported_valuation_methods_tool() -> List[str]:
    """List all valuation-method labels present in the database.

    Returns:
        Alphabetically sorted list such as ``["Average Cost", "FIFO", "LIFO", ...]``.
    """

    return list_supported_valuation_methods()


###############################################################################
#                             Public tool list                               #
###############################################################################

TOOLS = [
    search_company_names_tool,
    get_company_name_tool,
    get_valuation_method_id_tool,
    get_inventory_balance_tool,
    get_lifo_adjustment_amount_tool,  # decoy – included for completeness
    list_supported_valuation_methods_tool,
]
