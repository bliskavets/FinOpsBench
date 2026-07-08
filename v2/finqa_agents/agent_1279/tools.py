import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def _connect():
    """Internal helper to obtain a read-only connection to the finance DB."""
    # SQLite has no explicit read-only flag before 3.41.  For our purposes we
    # just open a regular connection – the agent is not given any write tools.
    return sqlite3.connect(DB_PATH)


# -------------------------- Public tool definitions --------------------------


def list_available_regions() -> List[str]:
    """Return a list of all regions for which berth information exists."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT region FROM region_berths ORDER BY region;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_berths_for_region_year(region: str, year: int) -> int:
    """Return the number of berths for *region* in *year*.

    If the (region, year) pair is not present in the database an error is
    raised so that the agent can react accordingly.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT berths FROM region_berths WHERE region = ? AND year = ?;",
            (region, year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No berth data found for region='{region}', year={year}.")
    return row[0]


def calculate_percentage_increase(start_value: int, end_value: int) -> int:
    """Compute the percentage increase from *start_value* to *end_value*.

    The value is rounded to the nearest whole percent because the financial
    report rounds to integers in its narrative text.  The function returns the
    *integer* percentage (e.g. 55 for a 55 % increase).
    """
    if start_value == 0:
        raise ValueError("start_value must be non-zero for percentage calculation.")
    pct = (end_value - start_value) / start_value * 100
    return round(pct)
