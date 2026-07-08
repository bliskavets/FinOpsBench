import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default path used by the generator


# ---------------------------------------------------------------------------
# Low-level helper (internal – NOT exposed as a tool to the agent)
# ---------------------------------------------------------------------------

def _open_conn():
    """Return a read-only SQLite connection to the synthetic DB."""
    # `uri=True` lets us open the file in read-only mode so accidental writes
    # from the agent will raise an error.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public tools – these are the only functions the agent sees.
# Each one contains a concise natural-language docstring which the
# agent can rely on for tool selection.
# ---------------------------------------------------------------------------

def find_facility_id_by_description(company: str, keyword: str) -> Optional[int]:
    """Return the id of the credit facility for *company* whose description
    contains *keyword* (case-insensitive). If nothing matches, return None."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT facility_id
        FROM   credit_facilities
        WHERE  LOWER(company) = LOWER(?)
          AND  LOWER(description) LIKE '%' || LOWER(?) || '%'
        LIMIT  1;
        """,
        (company, keyword),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_facility_commitment_amount_millions(facility_id: int) -> Optional[float]:
    """Return the total commitment (in millions) for the credit facility
    identified by *facility_id*. Returns None if the facility is not found."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT total_amount_millions FROM credit_facilities WHERE facility_id = ?;""",
        (facility_id,),
    )
    row = cur.fetchone()
    conn.close()
    return float(row[0]) if row else None


def get_loc_outstanding_millions(facility_id: int, utilisation_date: str) -> Optional[float]:
    """Return the amount of letters of credit outstanding (in millions) under
    the specified *facility_id* on *utilisation_date* (ISO YYYY-MM-DD).
    Returns None if no utilisation data is available for that date."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_outstanding_millions
        FROM   letters_of_credit
        WHERE  facility_id = ? AND utilisation_date = ?
        LIMIT  1;
        """,
        (facility_id, utilisation_date),
    )
    row = cur.fetchone()
    conn.close()
    return float(row[0]) if row else None


__all__ = [
    "find_facility_id_by_description",
    "get_facility_commitment_amount_millions",
    "get_loc_outstanding_millions",
]