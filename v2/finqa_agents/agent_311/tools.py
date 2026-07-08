import sqlite3
from typing import Union

# Path to the SQLite database created by `synthetic_db_generator.py`
DB_PATH = "synthetic_finance.db"


def get_cash_to_debt_ratio(year: int) -> float:
    """
    Retrieve the cash-to-debt ratio for a given fiscal year.

    The cash-to-debt ratio is stored in the database under the metric name
    "cash_to_debt_ratio" (it corresponds to the table row labelled
    "effect of subtracting cash from debt" in the financial report).

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g. 2006).

    Returns
    -------
    float
        The ratio expressed as a percentage value (e.g. 2.9 for 2.9%).
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT value_percent
            FROM financial_ratios
            WHERE metric = ? AND year = ?
            """,
            ("cash_to_debt_ratio", year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Cash-to-debt ratio for year {year} not found in DB.")
        return float(row[0])
    finally:
        conn.close()


def difference(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """
    Compute the change between two numeric values and round to one decimal place.

    This helper can be used to calculate the change in a financial ratio between
    two years (e.g. 2006 value minus 2005 value).
    """
    return round(float(new_value) - float(old_value), 1)
