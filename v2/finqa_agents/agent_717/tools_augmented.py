import sqlite3
from typing import List, Dict, Tuple, Any

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # database built by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    """Utility: run a read-only query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple[Any, ...] = ()) -> Tuple:
    """Utility: run a read-only query and return the first row (or None)."""
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# PUBLIC TOOLS — each function below is intended for the LLM agent to call
# ---------------------------------------------------------------------------


def list_change_sources_by_event(event_type: str) -> List[Dict[str, Any]]:
    """
   Return a list of all change sources of the specified event_type.

    Arguments
    ---------
    event_type : str
        Example values: "IRS", "Audit", "AccountingPolicy".

    Returns
    -------
    list of dict
        Each dict contains: {"id": int, "description": str}
    """
    rows = _fetchall(
        """
        SELECT id, description
        FROM change_sources
        WHERE event_type = ?
        ORDER BY id
        """,
        (event_type,),
    )
    return [{"id": r[0], "description": r[1]} for r in rows]


def get_latest_projected_impact_range(source_id: int) -> Tuple[int, int]:
    """
   Fetch the (low, high) projected reduction range for the most recent
    projection tied to a specific source.

    Arguments
    ---------
    source_id : int
        Primary key from change_sources.id

    Returns
    -------
    tuple (low, high)   -- integers in whole USD.
    """
    row = _fetchone(
        """
        SELECT low_reduction, high_reduction
        FROM projected_impacts
        WHERE source_id = ?
        ORDER BY date(as_of_date) DESC, id DESC
        LIMIT 1
        """,
        (source_id,),
    )
    if row is None:
        raise ValueError(f"No projected impacts found for source_id {source_id}")
    return int(row[0]), int(row[1])


def get_tax_benefit_balance(as_of_date: str) -> int:
    """
   Retrieve gross unrecognised tax benefit balance for a given date.

    as_of_date : str in format YYYY-MM-DD
    returns     : int (whole USD)
    """
    row = _fetchone(
        """
        SELECT gross_balance
        FROM tax_benefit_balances
        WHERE as_of = ?
        """,
        (as_of_date,),
    )
    if row is None:
        raise ValueError(f"No balance recorded for {as_of_date}")
    return int(row[0])

# ---------------------------------------------------------------------------
# Distractor / decoy tools (do NOT help to solve the asked question directly)
# ---------------------------------------------------------------------------


def total_hardware_purchases(year: int) -> float:
    """
   Return total dollar amount spent on hardware purchases in a specific year.
    Irrelevant to the tax-benefit question, included to increase search space.
    """
    rows = _fetchone(
        """
        SELECT SUM(amount)
        FROM hardware_purchases
        WHERE strftime('%Y', purchase_date) = ?
        """,
        (str(year),),
    )
    return float(rows[0]) if rows and rows[0] is not None else 0.0


def get_vendor_contact(name_substring: str) -> List[Dict[str, Any]]:
    """
   Return vendor contacts whose name contains the supplied substring.
    This tool is completely unrelated to the tax-benefit computation.
    """
    pattern = f"%{name_substring}%"
    rows = _fetchall(
        """
        SELECT name, email, phone, is_preferred
        FROM vendor_contacts
        WHERE name LIKE ?
        """,
        (pattern,),
    )
    return [
        {
            "name": r[0],
            "email": r[1],
            "phone": r[2],
            "is_preferred": bool(r[3]),
        }
        for r in rows
    ]
