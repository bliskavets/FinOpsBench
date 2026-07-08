import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default path where the synthetic database is generated


def _run_query(label: str) -> Optional[int]:
    """Internal helper to fetch the amount for a single label from the debt_maturities table."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT amount FROM debt_maturities WHERE label = ?", (label,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def fetch_maturity_amount(label: str) -> int:
    """
    Retrieve the scheduled debt maturity amount for a given year/label.

    Args:
        label: Year (e.g., "2011") or aggregate label (e.g., "total maturities").

    Returns:
        The corresponding dollar amount as an integer.
    """
    amount = _run_query(label)
    if amount is None:
        raise ValueError(f"No maturity amount found for label '{label}'.")
    return amount


def compute_percentage(part: int, whole: int, decimals: int = 1) -> str:
    """
    Compute the percentage that `part` represents of `whole`.

    The result is rounded to the specified number of decimal places and returned
    as a string with a trailing percent sign (e.g., "11.7%").
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with a zero denominator.")
    pct = round(100 * part / whole, decimals)
    # Ensure fixed number of decimals (e.g., 1 -> 11.7 not 11.70)
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(pct)


__all__ = [
    "fetch_maturity_amount",
    "compute_percentage",
]