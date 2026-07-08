import sqlite3
from pathlib import Path
from typing import List

# Path to the sqlite database generated in the previous step
DB_PATH = Path("synthetic_finance.db")


def _get_connection():
    """Internal helper to obtain a read-only sqlite connection."""
    # Using URI with mode=ro so accidental writes are prevented
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------

def get_sales_percentage(unit_name: str, fiscal_year: int) -> float:
    """
    Return the net-sales percentage for a given strategic merchandise unit in
    a particular fiscal year.

    Parameters
    ----------
    unit_name : str
        The strategic merchandise unit (e.g. "grocery", "health and wellness").
    fiscal_year : int
        Four-digit fiscal year, e.g. 2018.

    Returns
    -------
    float
        The percentage value (e.g. 56.0).
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT percentage
            FROM strategic_unit_sales_percentages
            WHERE LOWER(unit_name) = LOWER(?) AND fiscal_year = ?
            """,
            (unit_name, fiscal_year),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(
            f"No data found for unit '{unit_name}' in fiscal year {fiscal_year}."
        )
    return float(row[0])


def list_units_for_year(fiscal_year: int) -> List[str]:
    """
    Provide the list of strategic merchandise units that have a recorded
    percentage for the supplied fiscal year.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT unit_name
            FROM strategic_unit_sales_percentages
            WHERE fiscal_year = ?
            ORDER BY unit_name COLLATE NOCASE
            """,
            (fiscal_year,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def calculate_ratio(numerator: float, denominator: float) -> float:
    """
    Utility tool to compute the ratio of two numeric values (numerator / denominator).
    Returns a float.  The caller can perform any desired rounding.
    """
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero while calculating ratio.")
    return numerator / denominator
