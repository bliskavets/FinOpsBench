import sqlite3
from pathlib import Path
from typing import Optional

_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper (not intended to be used directly by the agent)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple = ()) -> Optional[float]:
    """Execute a query that is expected to return a single row / single column
    (scalar float value). Returns None if the query yields no rows.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' was not found. Make sure the synthetic "
            "database has been generated before using the tools."
        )

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_reported_net_income(year: int) -> float:
    """Return the reported net income (in millions) for the specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year for which to retrieve the reported net income.

    Returns
    -------
    float
        Net income as reported in the company statement, expressed in millions
        of dollars.
    """
    value = _fetch_single_value(
        "SELECT net_income_mil FROM financials WHERE year = ?", (year,)
    )
    if value is None:
        raise ValueError(f"No net income data found for year {year}.")
    return float(value)


def get_basic_earnings_per_share(year: int) -> float:
    """Return the basic earnings-per-share (EPS) figure as reported for the
    specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year for which the EPS should be retrieved.

    Returns
    -------
    float
        Basic EPS value as reported (not pro-forma), expressed in dollars per
        share.
    """
    value = _fetch_single_value(
        "SELECT basic_eps FROM financials WHERE year = ?", (year,)
    )
    if value is None:
        raise ValueError(f"No basic EPS data found for year {year}.")
    return float(value)
