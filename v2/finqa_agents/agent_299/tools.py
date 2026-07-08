import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import List

# Path to the SQLite database created by synthetic_db_generator.py
DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers (not exposed as tools)
###############################################################################

def _get_connection():
    """Return a read-only SQLite connection to the finance database."""
    # The URI mode=ro keeps the DB read-only so that agents cannot tamper with it
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

###############################################################################
# Tools available for the agent
###############################################################################

def list_available_debt_labels() -> List[str]:
    """
    Return a list with all debt labels stored in the finance database.
    Use this tool when you are not sure about the exact spelling of a label
    you want to query later with other tools.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT label FROM debt_summary ORDER BY label ASC;")
    labels = [row[0] for row in cur.fetchall()]
    conn.close()
    return labels


def get_debt_amount(label: str) -> int:
    """
    Return the numeric amount (in thousands of USD) associated with the provided
    debt label. The match is case-insensitive. If the label does not exist an
    empty result is returned.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount FROM debt_summary WHERE lower(label)=lower(?) LIMIT 1;",
        (label,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def compute_percentage(numerator: int, denominator: int, decimals: int = 1) -> str:
    """
    Compute (numerator / denominator) * 100 and return it as a percentage string
    rounded to the specified number of decimal places (default = 1).
    Example: compute_percentage(5, 8) -> '62.5%'
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing a percentage.")

    quantize_mask = "0." + ("0" * (decimals - 1)) + "1" if decimals > 0 else "0"
    percentage = (Decimal(numerator) / Decimal(denominator) * Decimal("100")).quantize(
        Decimal(quantize_mask), rounding=ROUND_HALF_UP
    )
    return f"{percentage}%"