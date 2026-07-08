import sqlite3
from datetime import datetime
from typing import List

_DB_PATH = "synthetic_finance.db"  # default relative path where the DB is created by the generator

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools – the agent cannot call these)
# ---------------------------------------------------------------------------

def _normalise_index_name(name: str) -> str:
    """Return the normalised form of *index_name* as stored in the DB."""
    return name.strip().lower()


def _parse_date(date_str: str) -> str:
    """Accept a variety of common U.S.-style date strings and return ISO YYYY-MM-DD.

    The scenario uses the M/D/YYYY format (e.g. "5/9/2013"), so we support it
    as well as the already-normalised ISO form so that the agent can choose
    whichever is more convenient.
    """
    date_str = date_str.strip()

    # First, try ISO directly
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        pass

    # Next, try U.S. numeric month/day/year – allow single digit M or D
    try:
        dt = datetime.strptime(date_str, "%m/%d/%Y")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        pass

    # Finally, try lenient M/D/YY (unlikely in this scenario but cheap to add)
    try:
        dt = datetime.strptime(date_str, "%m/%d/%y")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        raise ValueError(f"Unrecognised date format: {date_str}")


# ===========================================================================
#                               TOOLS
# ===========================================================================


def list_available_dates(index_name: str) -> List[str]:
    """Return *sorted* list of all observation dates available for *index_name*.

    Dates are returned as ISO strings (YYYY-MM-DD).  If *index_name* does not
    exist in the database, an empty list is returned.
    """
    idx = _normalise_index_name(index_name)
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT obs_date
              FROM index_returns
             WHERE index_name = ?
             ORDER BY obs_date
            """,
            (idx,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_index_value_on_date(index_name: str, date: str) -> float:
    """Return the cumulative investment value for *index_name* on *date*.

    Parameters
    ----------
    index_name : str
        Name of the index or benchmark (case-insensitive).
    date : str
        Either ISO "YYYY-MM-DD" or U.S. numeric "M/D/YYYY" as used in the text.

    Returns
    -------
    float
        The value (e.g. 127.0) representing what $100 invested at inception
        would be worth on the specified date.
    """
    idx = _normalise_index_name(index_name)
    iso_date = _parse_date(date)

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT investment_val
              FROM index_returns
             WHERE index_name = ? AND obs_date = ?
            """,
            (idx, iso_date),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No data for index '{index_name}' on date '{date}'")
    return float(row[0])


def calculate_roi_percentage(initial_value: float, final_value: float) -> float:
    """Compute Return-on-Investment percentage given *initial* and *final* values.

    Formula:  (final – initial) / initial × 100
    """
    if initial_value == 0:
        raise ValueError("Initial value cannot be zero for ROI calculation")
    return (final_value - initial_value) / initial_value * 100.0
