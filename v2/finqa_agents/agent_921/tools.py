import sqlite3
from pathlib import Path
from typing import Dict, List, Union

# Default location where the synthetic database is created by `synthetic_db_generator.py`
DEFAULT_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper used internally by the tools (not exposed as a tool itself)
# ---------------------------------------------------------------------------

def _open_connection(db_path: Union[str, Path] = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a read-only sqlite connection to the synthetic database."""
    db_path = Path(db_path)
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file '{db_path}' was not found. Make sure to run the "
            "synthetic_db_generator script first."
        )
    # `uri=True` allows us to set the connection read-only for extra safety
    return sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tools – every function below is considered a separate tool callable
# by an agentic model.
# ---------------------------------------------------------------------------

def fetch_yearly_lease_payment(year: str, db_path: Union[str, Path] = DEFAULT_DB_PATH) -> int:
    """
    Return the future minimum lease payment scheduled for a particular year or
    bucket (e.g., "2016" or "thereafter").

    Parameters
    ----------
    year : str
        The year (or bucket label) whose lease payment should be retrieved.
    db_path : str | Path, optional
        Path to the sqlite database.  Defaults to the standard synthetic DB.

    Returns
    -------
    int
        The lease payment amount in thousands of U.S. dollars.
    """
    with _open_connection(db_path) as conn:
        cur = conn.execute(
            "SELECT amount_thousands FROM lease_payments WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No lease payment found for year '{year}'.")
        return row[0]

def fetch_total_minimum_lease_payments(db_path: Union[str, Path] = DEFAULT_DB_PATH) -> int:
    """
    Return the total future minimum lease payments under the capital lease
    obligation (in thousands of U.S. dollars).
    """
    with _open_connection(db_path) as conn:
        cur = conn.execute(
            "SELECT amount_thousands FROM lease_summary WHERE metric = 'total_minimum_lease_payments'"
        )
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("Total minimum lease payments metric missing from database.")
        return row[0]

def list_lease_payment_years(db_path: Union[str, Path] = DEFAULT_DB_PATH) -> List[str]:
    """
    Return a list of all year / bucket labels available in the lease payments
    schedule.  This is mostly a diagnostic helper – an agent might use it to
    discover the valid values that can be passed into `fetch_yearly_lease_payment`.
    """
    with _open_connection(db_path) as conn:
        cur = conn.execute("SELECT year FROM lease_payments ORDER BY year")
        return [row[0] for row in cur.fetchall()]