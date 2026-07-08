import sqlite3
from pathlib import Path
from typing import Union

DB_FILE = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not intended to be called by the language-model agent)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a read-only connection to the synthetic finance database."""
    if not DB_FILE.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {DB_FILE.resolve()}. Make sure the "
            "synthetic_db_generator.py script has been executed first."
        )
    # SQLite URI for opening a read-only database. Falls back to normal mode if URI
    # is not supported by the running python build.
    try:
        return sqlite3.connect(f"file:{DB_FILE}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        # Older versions of sqlite in Python might not have URI support compiled in –
        # open the DB normally in that case. We are not going to write to it anyway.
        return sqlite3.connect(DB_FILE)


# ---------------------------------------------------------------------------
# Public tools – these functions are exposed to the model-based agent
# ---------------------------------------------------------------------------

def get_employee_purchased_shares(year: int) -> float:
    """
    Retrieve the number of shares (in millions) that employees purchased in the
    specified calendar *year*.

    Parameters
    ----------
    year : int
        The year for which the information is requested (e.g. 2008, 2009).

    Returns
    -------
    float
        The amount of shares (in millions) bought by employees during the given
        year.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT shares_million FROM employee_share_purchases WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No share-purchase data available for the year {year} in the database."
            )
        return float(row[0])


def percent_change(new_value: Union[int, float], old_value: Union[int, float]) -> str:
    """
    Calculate the percentage change from *old_value* to *new_value* and return the
    result rounded to the nearest whole percentage point, formatted as a string
    with a trailing percent sign (e.g. "56%").

    This helper makes it easier for an agent to transform the raw numeric values
    obtained from other tools into the final, presentation-ready answer.
    """
    old_value = float(old_value)
    new_value = float(new_value)
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percent change because old_value is 0.")
    pct = round((new_value - old_value) / old_value * 100)
    return f"{pct}%"
