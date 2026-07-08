import sqlite3
from typing import List, Union

# NOTE:
# These helper functions are the ONLY interface an agent will get to the
# underlying data.  Direct SQL queries are intentionally disallowed.  All
# financial figures are expressed in millions of U.S. dollars unless
# explicitly stated otherwise.

_DB_PATH = "synthetic_finance.db"  # default location created by the DB generator


def _get_connection():
    """Internal helper that returns a read-only SQLite connection."""
    # SQLite does not support true read-only connections without attaching the
    # file system as read-only, but we can at least open it in URI mode with
    # immutable=1 to signal intent.  If the file does not exist the call will
    # raise, which is desirable in our context.
    uri = f"file:{_DB_PATH}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# PUBLIC TOOLS (these are the surface available to the language model)
# ---------------------------------------------------------------------------

def get_available_years() -> List[int]:
    """Return a list of years for which an *expected* rate of return figure is available.

    Useful when the agent first needs to discover what years can be queried
    before asking for the concrete data point.
    """
    with _get_connection() as conn:
        cur = conn.execute("SELECT year FROM expected_returns ORDER BY year;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_expected_return_millions(year: int) -> Union[float, None]:
    """Retrieve the expected return (in millions of USD) for the specified year.

    Parameters
    ----------
    year : int
        Calendar year to query (e.g., 2008).

    Returns
    -------
    float | None
        The expected return in millions, or *None* if the year is not present
        in the database.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT expected_return_million FROM expected_returns WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    return row[0] if row else None


def calculate_percentage_change(old: float, new: float) -> float:
    """Calculate the percentage change from *old* to *new*.

    Formula: ((new − old) / old) × 100

    The result is a signed floating-point number.  Positive values indicate an
    increase, negative values indicate a decrease.
    """
    if old == 0:
        raise ValueError("Cannot compute percentage change when the original value is zero.")
    return (new - old) / old * 100
