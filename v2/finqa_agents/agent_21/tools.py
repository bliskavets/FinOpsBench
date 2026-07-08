import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple

# ---------------------------------------------------------------------------
# Internal helper – **NOT** exposed as a tool. Establishes a read-only SQLite
# connection to the synthetic database that is expected to reside in the same
# directory (name: ``synthetic_finance.db``).  If the file is missing the tools
# will raise a RuntimeError, making the problem obvious during debugging.
# ---------------------------------------------------------------------------

_DB_FILENAME = "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:
    db_path = Path(__file__).parent / _DB_FILENAME
    if not db_path.exists():
        raise RuntimeError(
            f"Unable to locate the synthetic finance database at {db_path}."
        )

    # readonly = immutable = 1 avoids accidental writes
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public tool functions – These are the only entry-points an agent will see.
# ---------------------------------------------------------------------------

def list_all_repurchase_authorizations() -> List[Dict[str, str]]:
    """Return every share-repurchase authorisation on record.

    Each element of the returned list is a dict with two keys:
        - date:   ISO date string (YYYY-MM-DD)
        - amount: Authorised amount expressed in *billions* of USD (string)

    Example
    -------
    >>> list_all_repurchase_authorizations()
    [
        {'date': '2014-02-01', 'amount': '12.0'},
        {'date': '2016-02-01', 'amount': '10.0'}
    ]
    """
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT authorization_date, amount_billion FROM share_repurchase_authorizations ORDER BY authorization_date"
    )
    rows = cursor.fetchall()
    conn.close()

    # Convert to list[dict]
    return [
        {"date": r[0], "amount": str(r[1])}
        for r in rows
    ]


def get_repurchase_authorization_amount(date: str) -> Optional[float]:
    """Return the authorised amount (in billions USD) for the given ISO date.

    If the date is not found, returns ``None``.
    """
    try:
        # Basic validation so that absurd inputs are caught early.
        datetime.fromisoformat(date)
    except ValueError:
        raise ValueError("`date` must be an ISO formatted string YYYY-MM-DD")

    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT amount_billion FROM share_repurchase_authorizations WHERE authorization_date = ?",
        (date,),
    )
    row = cursor.fetchone()
    conn.close()
    return None if row is None else float(row[0])


def list_authorization_years() -> List[int]:
    """Quick helper that returns the *years* for which authorisations exist."""
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT DISTINCT substr(authorization_date, 1, 4) AS yr FROM share_repurchase_authorizations ORDER BY yr"
    )
    years = [int(r[0]) for r in cursor.fetchall()]
    conn.close()
    return years


# The tools are explicitly enumerated in a variable so that the agent wrapper
# can introspect and register them automatically if desired.
__all_tools__: List[Tuple[str, callable]] = [
    ("list_all_repurchase_authorizations", list_all_repurchase_authorizations),
    ("get_repurchase_authorization_amount", get_repurchase_authorization_amount),
    ("list_authorization_years", list_authorization_years),
]
