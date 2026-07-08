import sqlite3
from pathlib import Path
from typing import List, Dict

# Default location of the synthetic database.  The test harness as well as the
# other components of this environment will write the DB to this path.
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

######################################################################
# Internal helpers (not exposed as tools)                            #
######################################################################

def _get_connection():
    """Return a read-only connection to the SQLite database."""
    # URI mode with immutable=1 opens the DB in read-only mode which is safer in
    # multi-process evaluation environments.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)


def _fetchall(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    with _get_connection() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchall()

######################################################################
# Public tool functions – these are the ONLY surface the agent sees. #
######################################################################

def list_available_years() -> List[int]:
    """Return a sorted list of years for which data is available in the database.

    Example usage:
    >>> list_available_years()
    [2015, 2016, 2017]
    """
    rows = _fetchall("SELECT DISTINCT year FROM assets_under_supervision")
    years = sorted(row["year"] for row in rows)
    return years


def list_asset_classes() -> List[str]:
    """Return a sorted list of asset class names available in the database.

    The question will require selecting the correct asset class from this list.
    """
    rows = _fetchall("SELECT DISTINCT asset_class FROM assets_under_supervision")
    classes = sorted(row["asset_class"] for row in rows)
    return classes


def get_amount_for_asset_and_year(asset_class: str, year: int) -> float:
    """Retrieve the amount (in billions) for a particular asset class and year.

    Parameters
    ----------
    asset_class: str
        An exact match of the asset_class string as returned by
        `list_asset_classes()`.
    year: int
        The calendar year of interest.

    Returns
    -------
    float
        The amount measured in billions of USD.
    """
    rows = _fetchall(
        """
        SELECT amount_billion
        FROM assets_under_supervision
        WHERE asset_class = ? AND year = ?
        """,
        (asset_class, year),
    )
    if not rows:
        raise ValueError(f"No data for asset class '{asset_class}' in year {year}.")
    return float(rows[0]["amount_billion"])
