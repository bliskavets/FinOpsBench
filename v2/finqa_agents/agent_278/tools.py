import os
import sqlite3
from typing import Optional

DB_PATH_DEFAULT = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_conn(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a read-only connection to the sqlite db."""
    if db_path is None:
        db_path = DB_PATH_DEFAULT
    # `uri=True` allows us to open the database in read-only mode which is
    # helpful to avoid accidental writes by an agent.
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Primary tools that are sufficient (when combined) to answer the question.
# ---------------------------------------------------------------------------

def get_cross_border_total_for_year(year: int, db_path: Optional[str] = None) -> float:
    """Return the total cross-border outstandings amount (in millions) for a given year.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2006).
    db_path : str, optional
        Path to the sqlite database. Defaults to the standard synthetic file.

    Returns
    -------
    float
        Total cross-border outstanding amount expressed in millions of US dollars.
    """
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_millions FROM cross_border_totals WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No cross-border total recorded for year {year}.")
        return float(row[0])


def get_cross_border_percentage_of_total_assets(year: int, db_path: Optional[str] = None) -> float:
    """Return the percentage that cross-border outstandings represent of total consolidated assets for a given year.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2006).
    db_path : str, optional
        Path to the sqlite database. Defaults to the standard synthetic file.

    Returns
    -------
    float
        Percentage figure (e.g. 9.0 for 9%).
    """
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT pct_of_total_assets FROM cross_border_percentages WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No percentage recorded for year {year}.")
        return float(row[0])


# ---------------------------------------------------------------------------
# Helper/utility tool that performs finance-specific calculation.
# ---------------------------------------------------------------------------

def compute_total_consolidated_assets(cross_border_millions: float, percentage_of_total: float) -> float:
    """Compute total consolidated assets when given cross-border outstandings and their share.

    This function follows the relationship:
        cross_border = total_assets * (percentage / 100)
      ⇒ total_assets = cross_border / (percentage / 100)

    The returned value is expressed in the same units as `cross_border_millions`,
    i.e. millions of US dollars.
    """
    if percentage_of_total == 0:
        raise ValueError("Percentage must be non-zero to compute total assets.")
    return cross_border_millions / (percentage_of_total / 100.0)


# ---------------------------------------------------------------------------
# Decoy / supplementary tools (do not directly help answer but add realism).
# ---------------------------------------------------------------------------

def list_available_years(db_path: Optional[str] = None):
    """Return a sorted list of years for which any data is available."""
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM cross_border_totals UNION SELECT year FROM cross_border_percentages;")
        years = sorted({row[0] for row in cur.fetchall()})
    return years