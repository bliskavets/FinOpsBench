"""tool_proxy.py
================
Expose the helper functions from `tools_augmented.py` as *smolagents* tools
so they can be consumed by `agent_runner.py` via the global `TOOLS` list.

Every wrapper below is decorated with `@_make_tool`, converting the Python
callable into a `smolagents.Tool` object.  The wrappers simply forward the
arguments to the real implementation while providing fully-specified
Google-style docstrings.  *smolagents* relies on these docstrings to build the
JSON schema that is sent to the LLM, therefore **every argument and the
return value is documented**.
"""
from __future__ import annotations

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_brand_id,
    get_latest_divestiture_transaction_id,
    get_transaction_amount_in_mn,
    list_all_brands,
    list_amount_types_for_transaction,
    get_divestiture_buyer,
    list_all_transactions_of_type,
)

###############################################################################
# Primary tools – required for the optimal reasoning path
###############################################################################


@_make_tool
def get_brand_id_tool(brand_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a brand.

    Args:
        brand_name: Brand name (case-insensitive), e.g. "Starter".

    Returns:
        Integer primary-key ID that uniquely identifies the supplied brand.
    """

    return get_brand_id(brand_name)


@_make_tool
def get_latest_divestiture_transaction_id_tool(brand_id: int) -> int:  # noqa: D401
    """Fetch the most recent divestiture transaction ID for a brand.

    Args:
        brand_id: Numeric identifier obtained from ``get_brand_id_tool``.

    Returns:
        Transaction ID (``int``) corresponding to the latest divestiture
        recorded for the given brand.
    """

    return get_latest_divestiture_transaction_id(brand_id)


@_make_tool
def get_transaction_amount_in_mn_tool(transaction_id: int, amount_type: str) -> float:  # noqa: D401
    """Retrieve a monetary amount for a transaction.

    Args:
        transaction_id: Identifier of the transaction whose amount is needed.
        amount_type: Type of amount requested – e.g. ``"proceeds"`` or
            ``"gain"``.

    Returns:
        The requested amount expressed in *millions of U.S. dollars*.
    """

    return get_transaction_amount_in_mn(transaction_id, amount_type)

###############################################################################
# Supplementary / distraction tools – not required for the best-possible plan
###############################################################################


@_make_tool
def list_all_brands_tool() -> List[str]:  # noqa: D401
    """List every brand contained in the database.

    Args:
        None

    Returns:
        Alphabetically-sorted list of brand names.
    """

    return list_all_brands()


@_make_tool
def list_amount_types_for_transaction_tool(transaction_id: int) -> List[str]:  # noqa: D401
    """List the types of monetary amounts recorded for a transaction.

    Args:
        transaction_id: Transaction identifier.

    Returns:
        List of amount-type strings such as ``["proceeds", "gain"]``.
    """

    return list_amount_types_for_transaction(transaction_id)


@_make_tool
def get_divestiture_buyer_tool(brand_name: str) -> str:  # noqa: D401
    """Return the buyer’s name for a brand divestiture.

    Args:
        brand_name: Brand that was sold, e.g. "Starter".

    Returns:
        Name of the counter-party that purchased the specified brand.
    """

    return get_divestiture_buyer(brand_name)


@_make_tool
def list_all_transactions_of_type_tool(tx_type: str) -> List[int]:  # noqa: D401
    """Return IDs of every transaction whose type matches *tx_type*.

    Args:
        tx_type: Transaction type filter, e.g. ``"Divestiture"``.

    Returns:
        List of transaction IDs whose ``type`` column equals *tx_type*.
    """

    return list_all_transactions_of_type(tx_type)

###############################################################################
# Public export – this is what `agent_runner.py` imports
###############################################################################

TOOLS = [
    # Core tools
    get_brand_id_tool,
    get_latest_divestiture_transaction_id_tool,
    get_transaction_amount_in_mn_tool,
    # Extra / distractor tools
    list_all_brands_tool,
    list_amount_types_for_transaction_tool,
    get_divestiture_buyer_tool,
    list_all_transactions_of_type_tool,
]
