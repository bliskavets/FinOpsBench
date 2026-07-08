import sqlite3
from pathlib import Path
from typing import Union

# -----------------------------------------------------------------------------
# tools.py  –  Abstractions that expose ONLY the information necessary to solve
#              the task while hiding the underlying SQL layer.
# -----------------------------------------------------------------------------
# The database file is expected to be generated beforehand by
# synthetic_db_generator.py and live at the default location
# ``synthetic_finance.db`` (unless an ENV override is supplied).
# -----------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")


def _open_connection():
    """Utility: open a read-only connection to the SQLite database."""
    # We purposefully open the DB in read-only mode so that the agent cannot
    # mutate the data even if it tried to.
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# -----------------------------------------------------------------------------
# TOOL 1
# -----------------------------------------------------------------------------

def get_risk_free_rate(year: int) -> Union[float, None]:
    """Return the risk-free rate of return (in % points, e.g. 2.7) for a given year.

    Parameters
    ----------
    year : int
        Calendar year for which to fetch the risk-free rate.

    Returns
    -------
    float or None
        The percentage value (for example ``2.7``) if the year exists in the
        database, otherwise ``None``.
    """
    with _open_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT rate FROM risk_free_rates WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])


# -----------------------------------------------------------------------------
# TOOL 2
# -----------------------------------------------------------------------------

def compute_percentage_change(new_rate: float, old_rate: float) -> float:
    """Compute the percentage change between two values.

    This follows the standard finance/math definition:
        percentage_change = (new - old) / old * 100

    The function purposely does **not** format the result so that callers can
    decide how to present the number (e.g. rounding vs keeping decimals).
    """
    if old_rate == 0:
        raise ValueError("Old rate cannot be zero when computing percentage change.")
    return (new_rate - old_rate) / old_rate * 100
