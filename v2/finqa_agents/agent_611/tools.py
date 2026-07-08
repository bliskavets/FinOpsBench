"""Tools for interacting with the synthetic finance database.
All functions are **thin abstractions** on top of the underlying SQLite
store so that an agent has to compose several of them to reach the final
answer.
"""

import sqlite3
from pathlib import Path
from typing import List

# The default location of the SQLite database that is created by
# ``synthetic_db_generator.py``.  The file is expected to be in the same
# directory in which the code is executed unless an absolute path is
# supplied explicitly by the caller.
DB_PATH = Path("synthetic_finance.db")


def _get_connection(db_path: Path = DB_PATH):
    """Return a read-only connection to the SQLite database."""
    # URI format with immutable=1 opens the DB in read-only mode which is
    # perfectly sufficient for our purposes and avoids accidental writes.
    return sqlite3.connect(f"file:{db_path}?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def list_future_lease_periods(company: str, as_of_year: int) -> List[str]:
    """Return a list of *period_label* values for which future lease
    payments are recorded for *company* and *as_of_year*.

    The label "total" is excluded because it is an aggregate, not a period.
    """
    query = (
        """
        SELECT period_label
        FROM   lease_future_payments
        WHERE  company = ?
          AND  as_of_year = ?
          AND  period_label <> 'total'
        ORDER BY id ASC
        """
    )
    with _get_connection() as conn:
        rows = conn.execute(query, (company, as_of_year)).fetchall()
    return [row[0] for row in rows]


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def get_lease_payment(company: str, period_label: str, as_of_year: int) -> float:
    """Return the *amount_millions* for (*company*, *period_label*, *as_of_year*).
    Raises *ValueError* if the requested row does not exist.
    """
    query = (
        """
        SELECT amount_millions
        FROM   lease_future_payments
        WHERE  company = ?
          AND  period_label = ?
          AND  as_of_year = ?
        """
    )
    with _get_connection() as conn:
        row = conn.execute(query, (company, period_label, as_of_year)).fetchone()
    if row is None:
        raise ValueError(
            f"No lease payment found for company='{company}', period_label='{period_label}', as_of_year={as_of_year}."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# Tool 3
# ---------------------------------------------------------------------------

def calculate_percentage(numerator: float, denominator: float, round_to: int = 0) -> str:
    """Return *numerator / denominator* expressed as a percentage string.

    The *round_to* argument controls the number of decimal places (default: 0)."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; cannot compute percentage.")

    pct = numerator / denominator * 100.0
    pct_rounded = round(pct, round_to)
    # Format like "15%" or "15.3%" depending on *round_to*
    if round_to == 0:
        return f"{int(pct_rounded)}%"
    else:
        return f"{pct_rounded}%"