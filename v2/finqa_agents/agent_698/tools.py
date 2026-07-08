import sqlite3
from pathlib import Path

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Helper
###############################################################################

def _get_connection():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic DB not found at {_DB_PATH}. Run synthetic_db_generator.py first."
        )
    conn = sqlite3.connect(str(_DB_PATH))
    conn.row_factory = lambda cursor, row: row[0]  # return single column directly
    return conn

###############################################################################
# Public tools
###############################################################################

def get_rent_expense_for_year(year: int) -> float:
    """Return SG&A rent expense (in millions USD) for the specified fiscal year.
    
    Args:
        year: Four-digit fiscal year (e.g., 2016)
    Returns:
        Float value representing rent expense recorded within selling, general & administrative expense for that year.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT rent_million FROM rent_expense_sgna WHERE year = ?;",
            (year,),
        )
        result = cur.fetchone()
        if result is None:
            raise ValueError(f"No rent expense data found for year {year}.")
        return float(result)

def calculate_percentage_change(old_value: float, new_value: float) -> str:
    """Calculate the percentage change from old_value to new_value.

    The answer is rounded to the nearest whole percentage and returned as a
    string with a percent sign, e.g. "31%".
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    pct = round((new_value - old_value) / old_value * 100)
    return f"{int(pct)}%"