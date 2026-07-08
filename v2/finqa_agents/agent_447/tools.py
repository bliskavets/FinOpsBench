import sqlite3
from pathlib import Path
from typing import Optional

_DB_PATH = Path("synthetic_finance.db")


def _get_connection(db_path: Optional[Path] = None):
    """Return a read-only connection to the SQLite database.

    A private helper so that each tool does not have to duplicate boilerplate.
    The path defaults to the canonical name used in this environment
    (``synthetic_finance.db``) but can be overridden for tests.
    """
    path = db_path or _DB_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at {path.absolute()} — did you run the generator?"
        )
    # `uri=True` lets us open the DB in read-only mode for extra safety
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#                           PUBLIC TOOLS (API)
# ---------------------------------------------------------------------------


def get_avg_exposure(year: int) -> float:
    """Return the three-year *average exposure* (in billions) for the given year.

    Parameters
    ----------
    year : int
        Calendar year for which the average exposure is requested (e.g., 2017).

    Returns
    -------
    float
        The average exposure expressed in billions of USD.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT avg_exposure_billion FROM derivative_metrics WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No avg exposure data found for year {year}.")
        return float(row[0])


def get_derivative_receivables(year: int) -> float:
    """Return *derivative receivables, net of all collateral* (in billions) for a year.

    Parameters
    ----------
    year : int
        Calendar year for which the figure is requested.

    Returns
    -------
    float
        Derivative receivables (net of all collateral) in billions of USD.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT derivative_receivables_billion FROM derivative_metrics WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No derivative receivables data found for year {year}.")
        return float(row[0])