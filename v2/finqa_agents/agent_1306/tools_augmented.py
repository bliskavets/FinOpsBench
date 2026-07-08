import sqlite3
from typing import List, Dict, Any, Optional

"""
Augmented tool-layer for the synthetic finance database
------------------------------------------------------
This module exposes **high-level helper functions** that an LLM agent can call
in order to retrieve information from the *augmented* database created by
``synthetic_db_generator_augmented.py``.  In the augmented schema, data is
spread across several dimension / fact tables so an agent has to perform
multiple steps (year → year_id, share type → share_type_id, etc.) to reach the
final figure.

Only a subset of these tools is actually required to answer the target
question.  A handful of additional functions are provided to increase the
search space and lure a careless agent down the wrong path.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper (internal)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # allow dict-like access
    return conn

# ---------------------------------------------------------------------------
# Dimension look-ups
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return all fiscal years present in the *years* table, sorted."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT fiscal_year FROM years ORDER BY fiscal_year")
        return [row[0] for row in cur.fetchall()]


def get_year_record(year: int) -> Optional[Dict[str, Any]]:
    """Retrieve the *years* record for a given fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year (e.g., 2014).

    Returns
    -------
    dict | None
        A mapping with keys ``id`` and ``notes`` or ``None`` if the year does
        not exist.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT id, notes FROM years WHERE fiscal_year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            return None
        return {"id": row["id"], "notes": row["notes"]}


def list_share_types() -> List[str]:
    """Return all share-type codes available in the *share_types* table."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT code FROM share_types ORDER BY code")
        return [row[0] for row in cur.fetchall()]


def get_share_type_record(code: str) -> Optional[Dict[str, Any]]:
    """Fetch the share-type record (id & description) for a given code."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT id, description FROM share_types WHERE code = ?", (code.upper(),)
        )
        row = cur.fetchone()
        if row is None:
            return None
        return {"id": row["id"], "description": row["description"]}

# ---------------------------------------------------------------------------
# Fact retrievals (core & distractions)
# ---------------------------------------------------------------------------

def get_weighted_avg_shares(year_id: int, share_type_id: int) -> Optional[float]:
    """Return the weighted-average *shares_millions* for the given combination.

    Note: Callers must first translate *natural* keys (fiscal year, share-type
    code) to the surrogate keys accepted here.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT shares_millions
              FROM weighted_avg_shares
             WHERE year_id = ? AND share_type_id = ?
            """,
            (year_id, share_type_id),
        )
        row = cur.fetchone()
        return row[0] if row else None


# -------------------------- Distractor helpers -----------------------------

def get_closing_price(year: int) -> Optional[float]:
    """Return the closing share price (a distraction)."""
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT sp.closing_price
              FROM share_prices sp
              JOIN years y ON y.id = sp.year_id
             WHERE y.fiscal_year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_equity_award_count(year: int) -> Optional[int]:
    """Return the number of outstanding equity awards (another distraction)."""
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT ea.award_count_thousands
              FROM equity_awards ea
              JOIN years y ON y.id = ea.year_id
             WHERE y.fiscal_year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        return row[0] if row else None