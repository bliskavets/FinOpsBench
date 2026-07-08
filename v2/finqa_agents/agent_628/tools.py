import sqlite3
from typing import List

# Path to the SQLite database created by `synthetic_db_generator.py`
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def get_operating_cash_flow(year: int) -> float:
    """
    Retrieve the amount of cash flow from operating activities (in millions USD)
    for the given calendar year.
    Args:
        year (int): Four-digit year (e.g. 2007)
    Returns:
        float: Cash flow from operating activities in millions USD
    Raises:
        ValueError: If the requested year is not present in the database.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT operating_cash_flow FROM cash_flows WHERE year = ?;",
            (year,)
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No cash-flow data found for year {year}.")
    return float(row[0])

# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def compute_percentage_change(new_value: float, old_value: float, decimal_places: int = 1) -> str:
    """
    Calculate the percentage change from `old_value` to `new_value` and return
    a human-readable string formatted with a trailing percent sign.

    Args:
        new_value (float): The newer value (numerator of the change).
        old_value (float): The older/base value (denominator of the change).
        decimal_places (int, optional): Number of digits after the decimal
            point to keep. Defaults to 1.

    Returns:
        str: The percentage change rounded to the requested precision,
             followed by the '%' character (e.g. "67.7%").
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percentage change.")

    pct = (new_value - old_value) / old_value * 100.0
    pct_rounded = round(pct, decimal_places)
    return f"{pct_rounded}%"

# ---------------------------------------------------------------------------
# Optional convenience tool (not strictly required, but may be helpful)
# ---------------------------------------------------------------------------

def list_years_with_cash_flow_data() -> List[int]:
    """
    Return a sorted list of all years for which cash-flow data is available
    in the database.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM cash_flows;")
        years = [row[0] for row in cur.fetchall()]
    return sorted(years)
