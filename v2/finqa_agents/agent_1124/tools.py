import sqlite3
from pathlib import Path
from typing import Optional

_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _connect(db_path: Optional[Path] = None):
    """Return a read-only connection to the SQLite database."""
    if db_path is None:
        db_path = _DB_PATH
    # open in read-only mode for safety
    uri_path = f"file:{db_path.as_posix()}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)

# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------

def get_impairment_charge(reporting_unit: str, impairment_date: str) -> int:
    """
    Return the goodwill impairment charge (in millions of USD) recorded for the
    specified reporting unit on the given date.

    Arguments
    ---------
    reporting_unit : str
        The name of the reporting unit, e.g. "Surface Mining & Technology".
    impairment_date : str
        The date of the impairment event in ISO-8601 format (YYYY-MM-DD).
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT impairment_charge_millions
            FROM goodwill_impairments
            WHERE reporting_unit = ? AND impairment_date = ?
            """,
            (reporting_unit, impairment_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No impairment record found for the given inputs.")
        return int(row[0])


def get_remaining_goodwill(reporting_unit: str, impairment_date: str) -> int:
    """
    Return the amount of goodwill (in millions of USD) that remained after the
    impairment recorded on the given date for the specified reporting unit.
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT remaining_goodwill_millions
            FROM goodwill_impairments
            WHERE reporting_unit = ? AND impairment_date = ?
            """,
            (reporting_unit, impairment_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No impairment record found for the given inputs.")
        return int(row[0])


def compute_pre_impairment_goodwill(impairment_charge_millions: int, remaining_goodwill_millions: int) -> int:
    """
    Calculate the goodwill balance immediately prior to an impairment event.

    Pre-impairment goodwill = impairment charge + post-impairment remaining goodwill.
    """
    return impairment_charge_millions + remaining_goodwill_millions
