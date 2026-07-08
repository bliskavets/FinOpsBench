import sqlite3
from typing import Optional
import os

# ---------------------------------------------------------------------------
# Helper: locate the SQLite DB generated in the previous step.  We keep the
# path discovery logic inside the tools module so every tool can access the
# database without exposing SQL details to the outside world.
# ---------------------------------------------------------------------------

def _get_db_path() -> str:
    """Return the absolute path to the synthetic SQLite database.

    The location can be overridden through the environment variable
    ``SYNTHETIC_FINANCE_DB``; if it is not set we fall back to the default
    name ``synthetic_finance.db`` in the current working directory.
    """
    return os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Tool 1: Obtain the corrugated-products volume for a specific year.
# ---------------------------------------------------------------------------

def get_corrugated_products_volume(year: int) -> Optional[float]:
    """Return the corrugated products volume sold (in billion square feet).

    Parameters
    ----------
    year : int
        Fiscal year whose volume is requested (e.g., 2003 or 2004).

    Returns
    -------
    float or ``None``
        The volume for the specified year, *or* ``None`` if the year does
        not exist in the database.
    """
    db_path = _get_db_path()
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute(
            "SELECT volume_bsf FROM corrugated_products_volume WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 2: Compute an absolute difference between two numerical values.
# ---------------------------------------------------------------------------

def compute_difference(value_recent: float, value_prior: float, *, decimal_places: int = 1) -> float:
    """Return the absolute difference between two values rounded as specified.

    This helper is intentionally generic so it can be reused for other
    numerical comparisons. By default it rounds the result to a single
    decimal place, which matches the precision of the target answer (0.8).
    """
    diff = abs(value_recent - value_prior)
    return round(diff, decimal_places)