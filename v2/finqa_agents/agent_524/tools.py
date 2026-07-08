import sqlite3
from typing import Optional

# ---------------------------------------------------------------------------
# Basic helper – we keep a single connection open for all tool calls.  
# The database is assumed to be created by synthetic_db_generator.py and to
# reside in the working directory under the default name.
# ---------------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"
_conn: Optional[sqlite3.Connection] = None


def _get_conn() -> sqlite3.Connection:
    """Return a singleton sqlite3 connection to the synthetic database."""
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(_DB_PATH)
    return _conn

# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_total_berths_at_year(year: int) -> int:
    """
    Retrieve the aggregate number of cruise-fleet berths that existed at the
    end of the specified calendar year.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2013)

    Returns
    -------
    int
        Total berths available globally at year-end.
    """
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT total_berths FROM fleet_stats WHERE year_end = ?;", (year,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No berth information stored for year {year}")
    return row[0]

# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_additional_berths_for_period(start_year: int, end_year: int) -> int:
    """
    Return the cumulative number of NEW berths expected to be introduced to the
    global cruise fleet between *start_year* and *end_year* (both inclusive).

    The value is based on planned ship deliveries stored in the
    future_capacity_additions table.
    """
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT additional_berths
        FROM future_capacity_additions
        WHERE period_start = ? AND period_end = ?;
        """,
        (start_year, end_year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No capacity-addition record for {start_year}-{end_year} period"
        )
    return row[0]

# ---------------------------------------------------------------------------
# TOOL 3 (supplementary / potentially distracting but sometimes useful)
# ---------------------------------------------------------------------------

def get_expected_new_ships_for_period(start_year: int, end_year: int) -> int:
    """
    Return the number of ships expected to be placed in service in the period.
    This information is NOT strictly necessary to compute the percentage
    increase but may help with additional analyses.
    """
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT ships_expected
        FROM future_capacity_additions
        WHERE period_start = ? AND period_end = ?;
        """,
        (start_year, end_year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No record of expected ships for {start_year}-{end_year} period"
        )
    return row[0]

# ---------------------------------------------------------------------------
# Public list of the tools – handy for automatic discovery when wiring an
# LLM agent. Each entry is the callable itself.
# ---------------------------------------------------------------------------
TOOLS = [
    get_total_berths_at_year,
    get_additional_berths_for_period,
    get_expected_new_ships_for_period,
]