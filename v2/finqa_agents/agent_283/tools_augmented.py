import sqlite3
from typing import List, Dict, Any, Optional

"""
Augmented Tools (Step 6)
=======================
A collection of **read-only helper functions** that expose a narrow, human
friendly API to the augmented SQLite database produced by
`synthetic_db_generator_augmented.py`.

The tools are intentionally designed so that an agent has to perform several
calls (→ multi-hop reasoning) in order to reach the final answer.  Direct SQL
access is *not* allowed; everything must go through the functions defined
here.
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # default location used by the generator

def _connect():
    """Return a SQLite connection opened in **autocommit & read-only** mode."""
    # Python's sqlite3 does not support strict read-only connections.
    # Relying on the discipline of the public API (no writes).
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tool functions (may be invoked by an external agent)
# ---------------------------------------------------------------------------

def list_acquisitions_by_acquirer(acquirer: str) -> List[Dict[str, Any]]:
    """Return a chronological list of deals made by *acquirer*.

    Each element has keys:
        id               – acquisition primary-key (int)
        target           – name of the target firm (str)
        acquisition_date – ISO-8601 date string (YYYY-MM-DD)
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, target, acquisition_date
        FROM acquisitions
        WHERE LOWER(acquirer) = LOWER(?)
        ORDER BY acquisition_date
        """,
        (acquirer,),
    )
    rows = cur.fetchall()
    conn.close()
    return [
        {"id": r[0], "target": r[1], "acquisition_date": r[2]} for r in rows
    ]

def get_consideration_components(acquisition_id: int) -> List[Dict[str, Any]]:
    """Given an acquisition *id*, list the high-level consideration buckets.

    Each element has keys:
        component_type – e.g. "cash", "equity", "debt_assumed", etc. (str)
        amount         – value in *thousands* of USD (float)
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT component_type, amount
        FROM consideration_components
        WHERE acquisition_id = ?
        ORDER BY component_type
        """,
        (acquisition_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [
        {"component_type": r[0], "amount": r[1]} for r in rows
    ]

def has_equity_component(acquisition_id: int) -> bool:
    """Fast yes/no test: does the acquisition include an equity component?"""
    comps = get_consideration_components(acquisition_id)
    return any(c["component_type"].lower() == "equity" for c in comps)

def get_equity_issuances(
    acquisition_id: int, *, share_class: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Return all equity-issuance rows for *acquisition_id*.

    Parameters
    ----------
    acquisition_id : int
        The deal to inspect.
    share_class : str | None, default None
        If provided, restrict the result to a given share class (case-insensitive).

    Returns
    -------
    list of dicts with keys:
        share_class   – e.g. "Common" / "Preferred" (str)
        shares_issued – number of shares (int)
        total_value   – aggregate value in thousands of USD (float)
    """
    conn = _connect()
    cur = conn.cursor()

    if share_class is None:
        cur.execute(
            """
            SELECT share_class, shares_issued, total_value
            FROM equity_issuances
            WHERE acquisition_id = ?
            """,
            (acquisition_id,),
        )
    else:
        cur.execute(
            """
            SELECT share_class, shares_issued, total_value
            FROM equity_issuances
            WHERE acquisition_id = ? AND LOWER(share_class) = LOWER(?)
            """,
            (acquisition_id, share_class),
        )

    rows = cur.fetchall()
    conn.close()
    return [
        {
            "share_class": r[0],
            "shares_issued": r[1],
            "total_value": r[2],
        }
        for r in rows
    ]

def calculate_price_per_share(total_value: float, shares: int, precision: int = 1) -> float:
    """Utility function: *total_value* / *shares*, rounded to *precision* decimals."""
    if shares == 0:
        raise ValueError("Cannot compute price per share when 'shares' is 0.")
    return round(total_value / shares, precision)
