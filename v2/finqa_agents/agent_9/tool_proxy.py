from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose every public helper from *tools_augmented.py* as HuggingFace **smolagents**
`Tool` objects.  The heavy-lifting is done inside *tools_augmented.py* – this file
only (1) makes sure the backing SQLite DB exists and (2) wraps each callable
with `@smolagents.tools.tool` so that the agent can invoke them.

Each wrapper contains a fully-specified Google-style docstring because
`smolagents` insists that every positional/keyword argument listed in the
signature is documented under an ``Args:`` section.  Missing descriptions would
cause a ``DocstringParsingException`` during JSON-schema generation (see the
traceback in the prompt).
"""

from pathlib import Path
from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# 1️⃣  Ensure the augmented SQLite DB is present so that tool calls succeed.
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance_augmented.db")

if not _DB_PATH.exists():
    import synthetic_db_generator_augmented as _dbgen  # local import – only if needed

    conn = _dbgen.make_connection(_DB_PATH)
    try:
        _dbgen.create_schema(conn)
        _dbgen.insert_seed_data(conn)
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# 2️⃣  Import the *real* implementation functions.
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  (import after DB check)
    list_repurchase_period_ids,
    get_period_label,
    get_authorisation_id,
    list_transaction_ids,
    get_transaction_type,
    get_transaction_shares,
    get_transaction_price,
    get_total_shares_for_period,
    get_weighted_avg_price_for_period,
    list_authorisation_ids,
    get_authorisation_amount_millions,
)

###############################################################################
# 3️⃣  Thin passthrough wrappers – ONLY docstrings differ from originals.
###############################################################################


@_make_tool
def list_repurchase_period_ids_tool() -> List[int]:
    """Return every repurchase-period identifier.

    Args:
    Returns:
        A list of *period_id* integers in ascending order.
    """

    return list_repurchase_period_ids()


@_make_tool
def get_period_label_tool(period_id: int) -> str:
    """Return the human-readable label for a repurchase period.

    Args:
        period_id: Identifier of the repurchase period.

    Returns:
        The descriptive label corresponding to *period_id*.
    """

    return get_period_label(period_id)


@_make_tool
def get_authorisation_id_tool(period_id: int) -> int:
    """Return the board-authorisation ID linked to a repurchase period.

    Args:
        period_id: Identifier of the repurchase period.

    Returns:
        The *authorisation_id* associated with *period_id*.
    """

    return get_authorisation_id(period_id)


@_make_tool
def list_transaction_ids_tool(period_id: int) -> List[int]:
    """List all transaction IDs executed within a repurchase period.

    Args:
        period_id: Identifier of the repurchase period.

    Returns:
        A list of *txn_id* integers belonging to *period_id*.
    """

    return list_transaction_ids(period_id)


@_make_tool
def get_transaction_type_tool(txn_id: int) -> str:
    """Return the transaction type ("public" / "tax_withhold").

    Args:
        txn_id: Identifier of the transaction.

    Returns:
        The transaction type string for *txn_id*.
    """

    return get_transaction_type(txn_id)


@_make_tool
def get_transaction_shares_tool(txn_id: int) -> int:
    """Return the number of shares involved in a transaction.

    Args:
        txn_id: Identifier of the transaction.

    Returns:
        Shares repurchased in *txn_id*.
    """

    return get_transaction_shares(txn_id)


@_make_tool
def get_transaction_price_tool(txn_id: int) -> float:
    """Return the USD price per share paid in a transaction.

    Args:
        txn_id: Identifier of the transaction.

    Returns:
        Price per share (USD) for *txn_id*.
    """

    return get_transaction_price(txn_id)


@_make_tool
def get_total_shares_for_period_tool(period_id: int, txn_type: Optional[str] = None) -> int:
    """Aggregate shares repurchased within a period.

    Args:
        period_id: Identifier of the repurchase period.
        txn_type: Optional filter – "public" or "tax_withhold".  If *None*, all
            transactions are included.

    Returns:
        Total number of shares that meet the criteria.
    """

    return get_total_shares_for_period(period_id, txn_type=txn_type)


@_make_tool
def get_weighted_avg_price_for_period_tool(period_id: int) -> float:
    """Compute the weighted-average price per share for a period.

    Args:
        period_id: Identifier of the repurchase period.

    Returns:
        Weighted-average price (USD) paid across all transactions in *period_id*.
    """

    return get_weighted_avg_price_for_period(period_id)


@_make_tool
def list_authorisation_ids_tool() -> List[int]:
    """Return every board authorisation identifier.

    Args:
    Returns:
        A list of *authorisation_id* integers.
    """

    return list_authorisation_ids()


@_make_tool
def get_authorisation_amount_millions_tool(auth_id: int) -> float:
    """Return the authorised dollar value (in millions) for a board resolution.

    Args:
        auth_id: Identifier of the board authorisation record.

    Returns:
        Dollar amount authorised (millions USD) for *auth_id*.
    """

    return get_authorisation_amount_millions(auth_id)


# ---------------------------------------------------------------------------
# 4️⃣  The list imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_repurchase_period_ids_tool,
    get_period_label_tool,
    get_authorisation_id_tool,
    list_transaction_ids_tool,
    get_transaction_type_tool,
    get_transaction_shares_tool,
    get_transaction_price_tool,
    get_total_shares_for_period_tool,
    get_weighted_avg_price_for_period_tool,
    list_authorisation_ids_tool,
    get_authorisation_amount_millions_tool,
]
