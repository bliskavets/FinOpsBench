import sqlite3
from pathlib import Path
from typing import List, Optional

# Default location of the synthetic DB that the generator creates
_DEFAULT_DB_PATH = Path("synthetic_finance.db")


def _get_connection(db_path: Optional[Path] = None):
    """Return a read-only SQLite connection to the synthetic database.

    Parameters
    ----------
    db_path : pathlib.Path, optional
        Custom path to the database.  If omitted, the function looks for the
        file *synthetic_finance.db* in the current working directory.
    """
    path = db_path or _DEFAULT_DB_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Synthetic finance DB not found at {path.resolve()}. Did you run the generator?"
        )
    # `uri=True` lets us open the DB in read-only mode which is enough for tools
    return sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

def list_available_years_for_commercial_mortgage_obligations() -> List[int]:
    """Return a list of years for which we have *year-end* (December 31) balances
    of commercial mortgage recourse obligations.

    Example
    -------
    >>> list_available_years_for_commercial_mortgage_obligations()
    [2014, 2013]
    """
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT DISTINCT year
            FROM commercial_mortgage_recourse_obligations
            WHERE date_label = 'December 31'
            ORDER BY year DESC
            """
        ).fetchall()
    return [r[0] for r in rows]


def get_dec31_commercial_mortgage_obligation_balance(year: int) -> float:
    """Return the *December 31* balance (in millions) for commercial mortgage
    recourse obligations for the specified *year*.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2014).

    Returns
    -------
    float
        Balance expressed in millions of dollars.

    Raises
    ------
    ValueError
        If the requested year is not present in the database.
    """
    with _get_connection() as conn:
        row = conn.execute(
            """
            SELECT balance_millions
            FROM commercial_mortgage_recourse_obligations
            WHERE year = ? AND date_label = 'December 31'
            """,
            (year,),
        ).fetchone()
    if row is None:
        raise ValueError(f"No December 31 balance found for year {year}.")
    return float(row[0])
