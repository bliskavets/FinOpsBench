import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location created by the generator


def _get_connection(db_path: str = DB_PATH):
    """Internal helper – opens a read-only connection to the SQLite DB."""
    # SQLite URI for read-only mode.  If the file does not exist it will raise.
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tools that an autonomous agent can call.
# Each tool is deliberately focused so that the final answer is obtainable only
# after combining several tool calls (multi-hop reasoning).
# ---------------------------------------------------------------------------

def list_years_with_additions() -> List[int]:
    """Return a sorted list of fiscal years for which an "additions during period" entry exists."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT year FROM additions ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_additions_amount_for_year(year: int) -> int:
    """Fetch the additions amount (in thousands of dollars) for a given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2004).
    Returns
    -------
    int
        Amount corresponding to the line "additions during period ..." for that year.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT amount FROM additions WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No additions data found for year {year}")
    return row[0]


def compute_percentage_increase(base_value: int, new_value: int) -> float:
    """Compute the percentual increase from base_value to new_value, truncated to two decimals.

    Example: base_value=100, new_value=110  -> returns 10.0
    """
    if base_value == 0:
        raise ValueError("Base value cannot be zero when computing percentage increase")
    increase = new_value - base_value
    percentage = (increase / base_value) * 100
    # truncate (not round) to two decimals as in the expected reporting format
    truncated = int(percentage * 100) / 100.0
    return truncated
