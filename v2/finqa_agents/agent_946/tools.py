import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default location produced by synthetic_db_generator.py

# -------------------------
# Helper internals (not exposed as tools)
# -------------------------

def _get_connection():
    """Internal helper that opens a read-only SQLite connection to the synthetic DB."""
    # immutable=True ensures we never write from tool calls
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# -------------------------
# TOOL 1
# -------------------------

def fetch_company_performance(company_name: str, date_label: str) -> Union[float, None]:
    """
    Retrieve the cumulative-total-return index value (base 100) for a given company or index
    on a particular fiscal year label (e.g. "september2018").

    Arguments
    ---------
    company_name : str
        Exact name of the company / index as stored in the database (case-insensitive).
    date_label : str
        A label such as "september2013", "september2018", etc.

    Returns
    -------
    float | None
        The numeric value of the $100-base investment on that date, or `None` if no record exists.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT p.cumulative_value
            FROM companies c
            JOIN performance p ON p.company_id = c.id
            WHERE lower(c.name)=lower(?) AND lower(p.date_label)=lower(?);
            """,
            (company_name, date_label),
        )
        row = cur.fetchone()
        return row[0] if row else None

# -------------------------
# TOOL 2
# -------------------------

def compute_percentage_change(start_value: float, end_value: float) -> float:
    """
    Compute the percentage change between two values.

    Given a starting investment value and an ending investment value, this function
    returns the cumulative percentage return.  For example, start_value=100 and
    end_value=359 will yield 259.0 (meaning 259%).

    Parameters
    ----------
    start_value : float
        The initial investment value (base).
    end_value : float
        The value at the end of the period.

    Returns
    -------
    float
        Percentage cumulative return (not formatted; e.g. 259.0).
    """
    if start_value == 0:
        raise ValueError("start_value cannot be zero when computing percentage change")
    return (end_value - start_value) / start_value * 100.0
