import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

def _fetch_balance(year: int, label_keyword: str, db_path: Optional[str] = None) -> float:
    """Internal helper to fetch a single balance amount for the given year/label.

    Parameters
    ----------
    year : int
        Fiscal year for which the balance is requested (e.g., 2007).
    label_keyword : str
        A distinctive part of the label to match. For example,
        "balance as of january 1" or "balance as of december 31".
    db_path : str, optional
        Path to the SQLite database. Defaults to ``synthetic_finance.db``.

    Returns
    -------
    float
        The numeric amount associated with the requested label.
    """
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM tax_unrecognized_reconciliation
            WHERE fiscal_year = ?
              AND LOWER(label) LIKE LOWER(?) || '%'
            LIMIT 1;
            """,
            (year, label_keyword, ),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Balance with label starting '{label_keyword}' for year {year} not found in DB {path}."
            )
        return float(row[0])
    finally:
        conn.close()

def get_opening_unrecognized_tax_benefit_balance(year: int, db_path: Optional[str] = None) -> float:
    """Return the opening (January 1) balance of unrecognized tax benefits for the specified year."""
    return _fetch_balance(year, "balance as of january 1", db_path)

def get_closing_unrecognized_tax_benefit_balance(year: int, db_path: Optional[str] = None) -> float:
    """Return the closing (December 31) balance of unrecognized tax benefits for the specified year."""
    return _fetch_balance(year, "balance as of december 31", db_path)

def calculate_percentage_change(start_value: float, end_value: float) -> float:
    """Compute and return the percentage change from ``start_value`` to ``end_value``.

    The formula used is::

        ((end_value - start_value) / start_value) * 100
    """
    if start_value == 0:
        raise ZeroDivisionError("Start value is zero; cannot compute percentage change.")
    return ((end_value - start_value) / start_value) * 100
