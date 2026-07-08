import sqlite3
from typing import List, Dict, Any
from pathlib import Path

# All tools assume the SQLite database generated in the previous step lives in
# the same folder and is called ``synthetic_finance.db``.  If a different path
# is required at runtime, set the environment variable ``SYNTHETIC_DB_PATH``.
import os
_DB_PATH = Path(os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db"))

###########################################################################
# Internal DB helper (NOT exposed as a tool)
###########################################################################

def _open_conn():
    if not _DB_PATH.exists():
        raise FileNotFoundError(f"Database file '{_DB_PATH}' not found. Did you run the generator?")
    return sqlite3.connect(_DB_PATH)

###########################################################################
# TOOL 1 ------------------------------------------------------------------
###########################################################################

def list_merger_related_debt(merger_name: str) -> List[int]:
    """Return IDs of all debt instruments that are explicitly linked to the
    provided merger name.  The human-readable *name* of the merger must match
    exactly the value stored in the DB (case-insensitive).

    Example:
        >>> list_merger_related_debt("Certegy")
        [1]
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT di.id
               FROM mergers m
               JOIN debt_instruments di ON di.merger_id = m.id
              WHERE lower(m.name) = lower(?)""",
        (merger_name,),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows

###########################################################################
# TOOL 2 ------------------------------------------------------------------
###########################################################################

def get_debt_terms(debt_id: int) -> Dict[str, Any]:
    """Given a *debt instrument id*, return a dictionary with its principal
    (in millions of USD) and annual coupon rate (percentage).

    Returned keys:
        - principal_musd : float
        - coupon_percent: float

    Example output:
        {
          "principal_musd": 200.0,
          "coupon_percent": 4.75
        }
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT principal_musd, coupon_percent
               FROM debt_instruments
              WHERE id = ?""",
        (debt_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Debt instrument id {debt_id} not found in database.")
    return {"principal_musd": row[0], "coupon_percent": row[1]}

###########################################################################
# TOOL 3 ------------------------------------------------------------------
###########################################################################

def compute_annual_interest(principal_musd: float, coupon_percent: float) -> float:
    """Utility to compute the annual interest expense (in millions) given a
    *principal* amount expressed in millions of USD and an annual coupon rate
    expressed in percent.

    Example:
        >>> compute_annual_interest(200.0, 4.75)
        9.5
    """
    # Simple finance math: interest = principal * rate / 100
    return round(principal_musd * coupon_percent / 100.0, 2)

###########################################################################
# TOOL 4 (distractor) ------------------------------------------------------
###########################################################################

def list_all_maturities(after_year: int = 2000) -> List[Dict[str, Any]]:
    """Return a list of dictionaries for *all* debt instruments that mature
    **on or after** the provided year.  This helper is NOT needed to answer
    the target question but is available to the agent and may serve as a
    distraction.
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT di.id, m.name, di.description, di.maturity_year
               FROM debt_instruments di
               JOIN mergers m ON m.id = di.merger_id
              WHERE di.maturity_year >= ?
              ORDER BY di.maturity_year""",
        (after_year,),
    )
    out = [
        {
            "debt_id": r[0],
            "merger_name": r[1],
            "description": r[2],
            "maturity_year": r[3],
        }
        for r in cur.fetchall()
    ]
    conn.close()
    return out
