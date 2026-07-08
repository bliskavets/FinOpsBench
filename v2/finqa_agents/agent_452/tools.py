import sqlite3
from pathlib import Path
from typing import Optional

# Default location of the database that synthetic_db_generator.py creates.
DB_FILE = Path("synthetic_finance.db")

#######################################################################
# Low-level helper (kept private – *not* exposed as a tool to the LLM) #
#######################################################################

def _fetch_single_value(query: str, params: tuple, db_path: Path = DB_FILE):
    """Internal helper to run a SQL scalar query and return the first column."""
    if not db_path.exists():
        raise FileNotFoundError(
            f"Expected database file '{db_path}' was not found. Have you run the generator?"
        )

    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No matching row found for parameters %s" % (params,))
        return row[0]

########################
# Exposed LLM   tools  #
########################

def get_total_unrecognized_cost(as_of_date: str, db_path: Optional[str] = None) -> float:
    """
    Retrieve the total unrecognized compensation cost (in millions of dollars)
    for non-vested RSUs (with and without performance conditions) at the given
    reporting date.

    Parameters
    ----------
    as_of_date : str
        The reporting date in ISO format (YYYY-MM-DD), e.g. "2017-12-31".
    db_path : Optional[str]
        Path to the SQLite database. If omitted, "synthetic_finance.db" is used.

    Returns
    -------
    float
        The total unrecognized compensation cost, expressed in millions of dollars.
    """
    path = Path(db_path) if db_path else DB_FILE
    query = """
        SELECT total_unrecognized_million
          FROM rsu_unrecognized_cost
         WHERE as_of_date = ?
    """
    return float(_fetch_single_value(query, (as_of_date,), path))

def get_weighted_avg_remaining_life(as_of_date: str, db_path: Optional[str] = None) -> float:
    """
    Retrieve the weighted-average remaining life (in years) applicable to the
    non-vested RSUs at the given date.

    Parameters
    ----------
    as_of_date : str
        The reporting date in ISO format (YYYY-MM-DD).
    db_path : Optional[str]
        Path to the SQLite database. If omitted, "synthetic_finance.db" is used.

    Returns
    -------
    float
        The weighted-average remaining life in years.
    """
    path = Path(db_path) if db_path else DB_FILE
    query = """
        SELECT remaining_life_years
          FROM rsu_unrecognized_cost
         WHERE as_of_date = ?
    """
    return float(_fetch_single_value(query, (as_of_date,), path))

def compute_one_year_recognition(unrecognized_millions: float, remaining_life_years: float) -> float:
    """
    Compute the amount of unrecognized compensation cost that will be recognized
    over a single year, assuming straight-line expense recognition.

    The calculation simply divides the total unrecognized cost by the weighted
    average remaining life.

    Parameters
    ----------
    unrecognized_millions : float
        Total unrecognized compensation cost in millions of dollars.
    remaining_life_years : float
        Weighted-average remaining service period in years.

    Returns
    -------
    float
        Amount (in millions of dollars) expected to be recognized in one year.
    """
    if remaining_life_years <= 0:
        raise ValueError("Remaining life must be a positive number.")
    return unrecognized_millions / remaining_life_years
