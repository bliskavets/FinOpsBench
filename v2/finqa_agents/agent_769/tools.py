import sqlite3
from pathlib import Path
from typing import List, Dict, Union

"""
This module exposes high-level tools that an AI agent can use to reason about
pre-tax catastrophe losses stored in the synthetic_finance.db SQLite database.
The agent does NOT interact with SQL directly – every operation must go through
these helper functions, which represent realistic abstractions that a financial
analyst might have in a proprietary analytics library.
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _open_connection():  # pragma: no cover
    """Return a read-only SQLite connection to the synthetic database."""
    # SQLite URI for opening the file in read-only mode. Falls back to normal
    # mode if the Python version / SQLite build does not support uri=True.
    db_uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    try:
        conn = sqlite3.connect(db_uri, uri=True)
    except sqlite3.OperationalError:
        # Some environments do not support the read-only URI flag; open
        # normally but trust that the agent will not mutate the DB.
        conn = sqlite3.connect(str(_DB_PATH))
    return conn

# ---------------------------------------------------------------------------
# Public tool functions (the API the agent sees)
# ---------------------------------------------------------------------------

def list_available_catastrophe_years() -> List[int]:
    """Return a sorted list of calendar years for which catastrophe data exists."""
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM catastrophe_losses ORDER BY year ASC;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_pre_tax_catastrophe_loss(year: Union[int, str]) -> float:
    """Return the pre-tax catastrophe loss (in millions) for a specific year.

    Parameters
    ----------
    year : int or str
        Calendar year of interest (e.g., 2011).

    Returns
    -------
    float
        Loss amount in millions of dollars.

    Raises
    ------
    ValueError
        If the requested year is not present in the database.
    """
    year = int(year)  # allow passing year as string
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT pre_tax_loss_millions FROM catastrophe_losses WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No catastrophe loss data found for year {year}.")
    return float(row[0])


# Optional convenience wrapper – can be used by an agent but NOT required.

def get_losses_for_year_range(start_year: int, end_year: int) -> Dict[int, float]:
    """Return a mapping {year: loss} for all years in the inclusive range."""
    losses: Dict[int, float] = {}
    for yr in range(start_year, end_year + 1):
        losses[yr] = get_pre_tax_catastrophe_loss(yr)
    return losses

__all__ = [
    "list_available_catastrophe_years",
    "get_pre_tax_catastrophe_loss",
    "get_losses_for_year_range",
]