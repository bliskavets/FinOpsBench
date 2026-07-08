import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default path where the DB generator writes the file


def _fetch_discount_value(year: int, db_path: str = DB_PATH) -> Optional[float]:
    """Low-level helper: fetch discount value for a single year. Returns None if not found."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT discount_increase_musd
        FROM ae_liability_discount
        WHERE year = ?
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# -------------------------------------------------------------
# Public tools that an LLM agent can invoke
# -------------------------------------------------------------

def get_ae_discount_for_year(year: int) -> float:
    """Return the amount (in millions USD) by which statutory capital and surplus was increased in a given year due to the discounting of asbestos & environmental (A&E) liabilities."""
    value = _fetch_discount_value(year)
    if value is None:
        raise ValueError(f"No A&E discount data found for year {year}.")
    return value


def compute_percent_change(old_value: float, new_value: float, precision: int = 1) -> str:
    """Compute percentage change from old_value to new_value and return it as a string rounded to the given number of decimal places followed by a percent sign. Example: 1.9%."""
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percentage change.")
    percent = (new_value - old_value) / old_value * 100
    formatted = f"{percent:.{precision}f}%"
    return formatted