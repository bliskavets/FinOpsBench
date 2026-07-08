import sqlite3
from pathlib import Path
from typing import Optional

# Default location of the SQLite database that the environment generator creates
DB_FILENAME = "synthetic_finance.db"


def _get_connection(db_path: Optional[str] = None):
    """Utility: obtain a read-only connection to the SQLite database."""
    path = Path(db_path or DB_FILENAME)
    if not path.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {path.resolve()}. Make sure the database "
            "is generated before calling the tools."
        )
    # Using uri with immutable=1 makes the connection read-only which is safer for tool usage
    return sqlite3.connect(f"file:{path.as_posix()}?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_unrecognized_compensation_musd(report_date: str, award_type: str, db_path: Optional[str] = None) -> float:
    """Return the total unrecognized compensation expense (in millions of USD) for a given
    award type on the specified report date.

    Parameters
    ----------
    report_date : str
        The report date in ISO format (e.g. "2009-12-31").
    award_type : str
        The award category (e.g. "performance_retention").
    db_path : str, optional
        Path to the SQLite database. If omitted, the default synthetic DB location is used.

    Returns
    -------
    float
        Unrecognized compensation expressed in millions of USD.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT unrecognized_compensation_musd
              FROM compensation_expense
             WHERE report_date = ?
               AND award_type = ?
            """,
            (report_date, award_type),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No compensation expense entry found for date {report_date} and award '{award_type}'."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_nonvested_shares_thousand(report_date: str, award_type: str, db_path: Optional[str] = None) -> float:
    """Return the number of non-vested shares (in thousands) for the specified award type
    on the given report date.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT shares_thousand
              FROM nonvested_awards
             WHERE report_date = ?
               AND award_type = ?
            """,
            (report_date, award_type),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No non-vested share information for date {report_date} and award '{award_type}'."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 3 (utility conversion)
# ---------------------------------------------------------------------------

def convert_musd_to_usd(amount_musd: float) -> float:
    """Convert an amount expressed in millions of USD to plain USD."""
    return amount_musd * 1_000_000


# ---------------------------------------------------------------------------
# TOOL 4 (utility conversion)
# ---------------------------------------------------------------------------

def convert_thousand_to_units(shares_thousand: float) -> int:
    """Convert shares expressed in thousands to individual share units (rounded to int)."""
    return int(round(shares_thousand * 1_000))


# Register tools that the agent can import (*)
__all__ = [
    "get_unrecognized_compensation_musd",
    "get_nonvested_shares_thousand",
    "convert_musd_to_usd",
    "convert_thousand_to_units",
]