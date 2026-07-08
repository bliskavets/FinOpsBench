import sqlite3
from pathlib import Path

_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helper (NOT exposed to the agent).
# ---------------------------------------------------------------------------

def _query_single_value(sql: str, params: tuple):
    """Internal helper that runs a query expected to return a single float."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Expected synthetic_finance.db to exist. Run synthetic_db_generator.py first."
        )

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested data not found in the database.")
        return row[0]

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_effective_tax_rate(year: int, basis: str = "GAAP") -> float:
    """
    Retrieve the effective tax rate for a given fiscal *year* on a specified
    *basis* (e.g., "GAAP" or "AsAdjusted").

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2016).
    basis : str, default "GAAP"
        The reporting basis. Only "GAAP" exists in the minimal DB but the
        parameter is left to preserve realism and add a potential distraction.

    Returns
    -------
    float
        The effective tax rate expressed as a numeric percentage (e.g., 28.9
        means 28.9%).
    """
    sql = (
        """
        SELECT value
        FROM financial_metrics
        WHERE year = ? AND metric_name = 'Effective Tax Rate' AND value_type = ?
        """
    )
    return _query_single_value(sql, (year, basis))


def calculate_percentage_point_change(new_rate: float, old_rate: float) -> str:
    """
    Compute the change (in percentage points) between two tax rates.

    This tool intentionally returns a *formatted* string with a trailing
    percent sign so that the agent must piece together numeric retrieval and
    formatting in separate steps.

    Parameters
    ----------
    new_rate : float
        The newer period's rate (e.g., 28.9).
    old_rate : float
        The prior period's rate (e.g., 27.2).

    Returns
    -------
    str
        The absolute change rounded to one decimal place, suffixed with "%".
    """
    diff = round(new_rate - old_rate, 1)
    return f"{diff}%"