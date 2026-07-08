import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _query_db(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper that runs a read-only query on the SQLite database and
    returns all fetched rows.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows


# ---------------------------------------------------------------------------
#                         PUBLICLY EXPOSED TOOLS
# ---------------------------------------------------------------------------

def fetch_component_balance(component_name: str, fiscal_year: int) -> float:
    """Return the year-end balance (in millions) for a given accumulated OCI
    component and fiscal year.
    Example: fetch_component_balance("foreign currency translation", 2007) -> 368.8
    """
    rows = _query_db(
        """SELECT balance_million
            FROM oci_component_balances
            WHERE component_name = ? AND fiscal_year = ?""",
        (component_name.lower(), fiscal_year),
    )
    if not rows:
        raise ValueError(
            f"No balance found for component '{component_name}' in year {fiscal_year}."
        )
    # There should be a single row, grab first element of first row
    return float(rows[0][0])


def absolute_value(value: float) -> float:
    """Utility tool that returns the absolute value of a number. Can be used to
    convert a negative loss figure into a positive magnitude before further
    calculations.
    """
    return abs(value)


def calculate_percentage(numerator: float, denominator: float) -> float:
    """Return the percentage that `numerator` represents of `denominator`.
    The calculation is (numerator / denominator) * 100.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero while calculating percentage.")
    return (numerator / denominator) * 100
