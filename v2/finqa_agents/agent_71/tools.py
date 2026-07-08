"""Tools for answering questions about WestRock acquisition data.

Every function is a *tool* that can be invoked by an agent.  Each tool hides
SQL details and exposes a narrow, human-readable interface.

All amounts are expressed in *millions of U.S. dollars*.
"""

import sqlite3
from pathlib import Path
from typing import Optional

# Location of the synthetic database (default name is guaranteed by the
# generation script).  We resolve it relative to the current working dir so the
# tools work no matter where they are imported from.
_DB_FILE = Path("synthetic_finance.db").resolve()


def _query_value(sql: str, params: tuple) -> Optional[float]:
    """Execute *sql* expecting a single row / single column result.
    Returns the numeric value found or *None* if no row is returned.
    """
    with sqlite3.connect(str(_DB_FILE)) as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        return None if row is None else row[0]


# ---------------------------------------------------------------------------
#                        ───  HIGH-LEVEL DOMAIN TOOLS  ───
# ---------------------------------------------------------------------------


def get_acquisition_purchase_price(acquisition_name: str) -> float:
    """Return the total purchase price for the specified *acquisition_name*.

    Example:
        >>> get_acquisition_purchase_price("Star Pizza")
        34.6
    """
    result = _query_value(
        "SELECT purchase_price FROM acquisitions WHERE name = ?;",
        (acquisition_name,),
    )
    if result is None:
        raise ValueError(f"Acquisition not found: {acquisition_name}")
    return float(result)


def get_goodwill_amount(acquisition_name: str) -> float:
    """Return the amount allocated to goodwill for *acquisition_name*."""
    result = _query_value(
        """
        SELECT amount
          FROM allocations
          JOIN acquisitions ON acquisitions.id = allocations.acquisition_id
         WHERE acquisitions.name = ?
           AND allocations.allocation_type = 'goodwill';
        """,
        (acquisition_name,),
    )
    if result is None:
        raise ValueError(
            f"No goodwill amount recorded for acquisition: {acquisition_name}"
        )
    return float(result)


def get_customer_relationship_intangibles(acquisition_name: str) -> float:
    """Return the amount allocated to *customer relationship intangible assets*.

    Only this specific intangible class is needed to answer the current
    question, but the agent sees it as a separate hop from goodwill.
    """
    result = _query_value(
        """
        SELECT amount
          FROM allocations
          JOIN acquisitions ON acquisitions.id = allocations.acquisition_id
         WHERE acquisitions.name = ?
           AND allocations.allocation_type = 'customer_relationship_intangibles';
        """,
        (acquisition_name,),
    )
    if result is None:
        raise ValueError(
            f"No customer-relationship intangible amount for: {acquisition_name}"
        )
    return float(result)


# ---------------------------------------------------------------------------
# Miscellaneous / distraction tools (they do *not* help answer the question)
# ---------------------------------------------------------------------------


def list_all_acquisitions() -> list[str]:
    """Return the names of every acquisition in the database.

    This is a convenience tool that an agent *might* use, but it is **not**
    required to compute the final answer.
    """
    with sqlite3.connect(str(_DB_FILE)) as conn:
        cur = conn.execute("SELECT name FROM acquisitions ORDER BY name;")
        return [row[0] for row in cur.fetchall()]
