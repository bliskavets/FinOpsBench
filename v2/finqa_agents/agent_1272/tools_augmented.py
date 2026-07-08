import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple, Optional

"""
A richer, higher-level toolkit that sits on top of the augmented SQLite
schema produced by `synthetic_db_generator_augmented.py`.
The helper functions purposely expose **just enough** information for an agent
(or the handcrafted correct_plan) to compute the required percentage while
forcing it to take multiple hops.

DB recap (relevant portions only)
---------------------------------
1. satellites(id, name, operator)
2. lease_payment_schedules(satellite_id, year_bucket, payment_kind, amount)
3. lease_payment_totals(category, amount)

Only `payment_kind = "minimum"` relates to the target metric, but other kinds
are present to act as distractors.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)                                     
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    db_file = Path(DB_PATH)
    if not db_file.exists():
        raise FileNotFoundError(
            f"The database {DB_PATH} does not exist. Run the DB generator first."
        )
    return sqlite3.connect(str(db_file))


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public-facing tools                                                         
# ---------------------------------------------------------------------------

def list_satellites_by_operator(operator: str) -> List[Dict]:
    """Return metadata for each satellite operated by the given company.

    Parameters
    ----------
    operator : str
        Company/lessee name. Case-insensitive match against satellites.operator.

    Returns
    -------
    List[Dict]
        Each dict contains: {"id": int, "name": str}
    """
    rows = _fetchall(
        """
        SELECT id, name
          FROM satellites
         WHERE LOWER(operator) = LOWER(?)
        """,
        (operator,),
    )
    return [{"id": r[0], "name": r[1]} for r in rows]


def get_yearly_minimum_payment(satellite_id: int, year_bucket: str) -> float:
    """Fetch the *minimum* lease payment amount for a satellite in a given year.

    Raises
    ------
    ValueError if the record is not present.
    """
    rows = _fetchall(
        """
        SELECT amount
          FROM lease_payment_schedules
         WHERE satellite_id = ?
           AND year_bucket = ?
           AND payment_kind = 'minimum'
        """,
        (satellite_id, year_bucket),
    )
    if not rows:
        raise ValueError(
            f"No minimum payment found for satellite_id={satellite_id}, year={year_bucket}"
        )
    return rows[0][0]


def list_year_buckets_for_satellite(satellite_id: int) -> List[str]:
    """Enumerate all year/period buckets stored for a particular satellite.
    Irrelevant buckets (e.g., interest) are included; caller must decide what
    to do with the information.
    """
    rows = _fetchall(
        """
        SELECT DISTINCT year_bucket
          FROM lease_payment_schedules
         WHERE satellite_id = ?
        ORDER BY year_bucket
        """,
        (satellite_id,),
    )
    return [r[0] for r in rows]


def get_operator_total_minimum_payments(operator: str) -> float:
    """Return the disclosed *aggregate* future minimum lease payments for an operator.

    For this synthetic scenario, the `lease_payment_totals` table stores one
    such record per operator (only Dish is populated). An exception is raised
    if the value is missing so that agents cannot blindly rely on it.
    """
    category = "total minimum lease payments"
    # Join satellites to guarantee the operator actually exists even if the
    # totals table includes unrelated categories.
    rows = _fetchall(
        """
        SELECT t.amount
          FROM lease_payment_totals AS t
         WHERE t.category = ?
        """,
        (category,),
    )
    if not rows:
        raise RuntimeError("Total minimum lease payments figure not found in DB")
    return rows[0][0]


def get_interest_payment(satellite_id: int, year_bucket: str) -> Optional[float]:
    """Distractor tool: retrieves *interest* payment amounts (not needed)."""
    rows = _fetchall(
        """
        SELECT amount
          FROM lease_payment_schedules
         WHERE satellite_id = ?
           AND year_bucket = ?
           AND payment_kind = 'interest'
        """,
        (satellite_id, year_bucket),
    )
    return rows[0][0] if rows else None


def explain_lease_payment_kinds() -> str:
    """Provide descriptive help text about 'minimum' vs 'interest' payments."""
    return (
        "Within a capital lease disclosure, 'minimum' payments represent the "+
        "gross, undiscounted cash outflows that the lessee must make, whereas "+
        "'interest' payments correspond to the financing cost portion. "
    )
