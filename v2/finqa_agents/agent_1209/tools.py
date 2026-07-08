import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from typing import List

_DB_PATH = "synthetic_finance.db"  # tools assume the DB is generated beforehand and lives here

############################
# Low-level DB interaction #
############################

def _get_connection():
    """Return a read-only sqlite connection to the synthetic finance DB."""
    # Using URI mode to open read-only; if that fails, fall back to normal open so tests remain simple.
    try:
        return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(_DB_PATH)

###################
# Public tool API #
###################


def fetch_receipt_amount(year_label: str) -> int:
    """
    Retrieve the scheduled future minimum rental receipts (in thousands of USD)
    for a specific year label (e.g. "2007", "2010", "thereafter", "total").
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount FROM future_rental_receipts WHERE year_label = ? LIMIT 1",
        (year_label,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Year label '{year_label}' not found in the rental schedule table.")
    return row[0]


def fetch_available_year_labels() -> List[str]:
    """
    Return a list of all year labels present in the schedule (ordered as stored).
    Useful when an agent wants to inspect what granularities exist before
    requesting individual amounts.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT year_label FROM future_rental_receipts ORDER BY id")
    labels = [row[0] for row in cur.fetchall()]
    conn.close()
    return labels


def compute_percentage(numerator: int, denominator: int, decimal_places: int = 1) -> str:
    """
    Compute the percentage `numerator / denominator * 100` rounded to the desired
    number of decimal places and return it as a string with a trailing percent sign.

    Example:
        compute_percentage(1131677, 7384402, 1) -> "15.3%"
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage computation cannot be zero.")

    quant = "0." + ("0" * (decimal_places - 1)) + "1"  # e.g. "0.1" for 1 dp, "0.01" for 2 dp
    pct = (Decimal(numerator) / Decimal(denominator) * Decimal(100)).quantize(
        Decimal(quant), rounding=ROUND_HALF_UP
    )
    return f"{pct}%"
