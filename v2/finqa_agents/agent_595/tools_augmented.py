import sqlite3
from typing import List, Dict, Union

"""
tools_augmented.py  (Step 6)
-------------------------------------------------
An *extended* tool-box that sits on top of the **augmented** synthetic database
built in `synthetic_db_generator_augmented.py`.

Goals when designing this tool layer:

1.  Preserve limited / abstract access to raw SQL so that an agent must combine
    multiple calls (multi-hop) to derive the final answer.
2.  Provide a *superset* of useful operations – some are essential, while
    others are merely distracting (noise).  The agent has to decide which ones
    are relevant.
3.  Maintain human-readable function names and doc-strings so the agent can
    reason about the interface intuitively.

The answer to the target question (portion of standby letters of credit that
are current) can be reached with at least TWO hops:
    • hop 1 – retrieve the TOTAL amount for the commitment category
    • hop 2 – retrieve the amount expiring in the “current” year (2013)
    • lightweight local arithmetic to compute the percentage

Extra helper utilities (e.g., listing all commitment categories or computing
portfolio-wide statistics) are intentionally included to enlarge the search
space and tempt the agent down irrelevant paths.
"""

###############################################################################
# Internal helpers – NOT exposed to the agent (kept out of __all__)
###############################################################################

_DB_PATH = "synthetic_finance.db"  # Default location set by the generator


def _get_connection():
    """Return a read-only SQLite connection to the finance DB."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _get_commitment_id(cur: sqlite3.Cursor, commitment_type: str) -> int:
    cur.execute(
        """
        SELECT id FROM commitments
        WHERE LOWER(commitment_type) = LOWER(?)
        """,
        (commitment_type,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown commitment type: {commitment_type}")
    return row[0]

###############################################################################
# PUBLIC TOOLS – exposed to the agent
###############################################################################

def list_all_commitment_types() -> List[str]:
    """Return *every* commitment category stored in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT commitment_type FROM commitments ORDER BY commitment_type")
        return [r[0] for r in cur.fetchall()]


def get_total_commitment_amount(commitment_type: str) -> Union[int, float]:
    """Return the *aggregate* (all-years) dollar amount for a commitment type."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cid = _get_commitment_id(cur, commitment_type)
        cur.execute(
            "SELECT total FROM commitment_totals WHERE commitment_id = ?",
            (cid,),
        )
        row = cur.fetchone()
        if row is None:
            raise RuntimeError(f"Total not found for commitment id {cid}")
        return row[0]


def get_commitment_expiring_amount_for_year(commitment_type: str, year: int) -> Union[int, float]:
    """Return how much (in dollars) of *commitment_type* expires in *year*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cid = _get_commitment_id(cur, commitment_type)
        cur.execute(
            """
            SELECT amount FROM commitment_expirations
            WHERE commitment_id = ? AND year = ?
            """,
            (cid, year),
        )
        row = cur.fetchone()
        return row[0] if row is not None else 0.0


def get_years_with_nonzero_expiration(commitment_type: str) -> List[int]:
    """List every calendar year in which *commitment_type* has a non-zero expiry."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cid = _get_commitment_id(cur, commitment_type)
        cur.execute(
            """
            SELECT year FROM commitment_expirations
            WHERE commitment_id = ? AND amount > 0
            ORDER BY year
            """,
            (cid,),
        )
        return [r[0] for r in cur.fetchall()]


def get_portfolio_total_expiring_amount_for_year(year: int) -> Union[int, float]:
    """Return the *portfolio-wide* amount (across **all** commitments) expiring in a given year.
    Mostly a distraction for this particular question, but potentially useful in
    other tasks."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT SUM(amount) FROM commitment_expirations WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
        return row[0] if row is not None else 0.0

###############################################################################
# Public export list – only the names below will be reachable by the agent
###############################################################################

__all__ = [
    "list_all_commitment_types",
    "get_total_commitment_amount",
    "get_commitment_expiring_amount_for_year",
    "get_years_with_nonzero_expiration",
    "get_portfolio_total_expiring_amount_for_year",
]