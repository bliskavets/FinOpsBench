import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# -----------------------------------------------------------------------------
# Helpers – internal use only
# -----------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic finance DB.

    The DB is expected to live next to this tools.py file under the fixed name
    ``synthetic_finance.db``.  We open it in read-only mode to emphasise that
    tools expose *information* rather than allowing callers to mutate state.
    """
    # URI-style path required for opening in read-only mode
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# -----------------------------------------------------------------------------
# Public tool functions – these are the capabilities exposed to an agent
# -----------------------------------------------------------------------------

def fetch_total_dividends_paid(fiscal_year: int) -> Optional[float]:
    """Return the *total* cash dividends that were **paid** in the given fiscal
    year, expressed in *millions* of USD.

    Example usage (pseudocode):
        >>> dollars_mln = fetch_total_dividends_paid(2015)
        487.0
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_paid_million FROM dividends_paid WHERE fiscal_year = ?;",
            (fiscal_year,),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])


def fetch_quarterly_dividends_per_share(fiscal_year: int) -> List[Tuple[int, float]]:
    """Return a list of tuples ``(quarter, per_share_amount)`` for all quarterly
    cash dividends **declared** in the specified fiscal year.  The per-share
    amounts are in USD.

    The list is sorted by quarter ascending (1 through 4).  If the year has no
    recorded declarations, an empty list is returned.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT quarter, dividend_per_share
            FROM dividend_declarations
            WHERE fiscal_year = ?
            ORDER BY quarter ASC;
            """,
            (fiscal_year,),
        )
        records = [(int(qtr), float(amt)) for qtr, amt in cur.fetchall()]
    return records


# The list of symbols that will be imported when a user performs
# `from tools import *`.  This is also the list of capabilities that an agent
# sees.
__all__ = [
    "fetch_total_dividends_paid",
    "fetch_quarterly_dividends_per_share",
]