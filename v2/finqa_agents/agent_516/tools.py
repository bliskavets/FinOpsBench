import sqlite3
from pathlib import Path
from typing import List, Dict, Any

# IMPORTANT: every tool opens the database in *read-only* mode and
# closes it immediately afterwards.  The default location mirrors the
# generator script (synthetic_finance.db), but the path can be
# overridden – this is helpful for testing.
_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------
# Helper – not exposed as a tool.  It is used internally by the tools
# for connecting to the SQLite file.
# ---------------------------------------------------------------------

def _open_conn(db_path: Path = _DB_PATH) -> sqlite3.Connection:
    """Open the SQLite database in read-only mode so that tools cannot
    mutate the underlying data.  The URI trick with `mode=ro` prevents
    accidental writes.
    """
    uri_path = f"file:{db_path.as_posix()}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)

# ---------------------------------------------------------------------
# -----------------------------  TOOLS  --------------------------------
# ---------------------------------------------------------------------


def list_credit_facilities() -> List[str]:
    """Return the list of all credit-facility names currently stored in the
    synthetic finance database.

    Example:
        >>> list_credit_facilities()
        ['Syndicated Letter of Credit Facility',
         'Revolving Credit/LOC Facility',
         'Bilateral Letter of Credit Facility',
         'Funds at Lloyds Capital Facilities']
    """
    with _open_conn() as conn:
        cur = conn.execute("SELECT facility_name FROM credit_facilities ORDER BY id;")
        return [row[0] for row in cur.fetchall()]


def get_credit_limit_by_facility(facility_name: str) -> float:
    """Fetch the *credit-line limit* (in millions of USD) for the specified
    credit facility.  The lookup is case-insensitive.

    Args:
        facility_name: Descriptive name of the credit facility.

    Returns:
        A float representing the `credit_limit` value.  If the facility
        does not exist an exception is raised.
    """
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT credit_limit
              FROM credit_facilities
             WHERE LOWER(facility_name) = LOWER(?)
            """,
            (facility_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Facility not found: {facility_name}")
        return float(row[0])


def get_total_credit_line_limit() -> float:
    """Return the *total* credit-line limit across **all** facilities present
    in the table.  This is the sum of the `credit_limit` column.
    """
    with _open_conn() as conn:
        cur = conn.execute("SELECT SUM(credit_limit) FROM credit_facilities;")
        total, = cur.fetchone()
        return float(total)


def describe_credit_facility(facility_name: str) -> Dict[str, Any]:
    """Provide a structured representation (dict) of the selected credit
    facility containing its limit, usage, and expiry date.  This is a
    *convenience* helper that agents may use for deeper inspection but
    is **not** strictly required to compute the final answer.
    """
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT facility_name, credit_limit, usage, expiry_date
              FROM credit_facilities
             WHERE LOWER(facility_name) = LOWER(?)
            """,
            (facility_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Facility not found: {facility_name}")
        keys = ["facility_name", "credit_limit", "usage", "expiry_date"]
        return dict(zip(keys, row))