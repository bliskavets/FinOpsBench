import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper (internal – NOT exposed as a tool). It opens the DB, runs
# a parametrised query and returns a single scalar value.  All public tools
# rely on this so the agent never touches SQL directly.
# ---------------------------------------------------------------------------

def _fetch_amount(year: int, category: str) -> int:
    """Internal helper that fetches the *amount* for a (year, category) pair."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM   capital_expenditures
            WHERE  year = ? AND category = ?
            """,
            (year, category),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data for year={year}, category={category}")
        return row[0]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# PUBLIC TOOLS (visible to the agent)
# ---------------------------------------------------------------------------


def get_second_generation_leasing_costs(year: Union[int, str]) -> int:
    """Return the dollar amount (in thousands) of *second-generation leasing costs* for the given year."""
    yr = int(year)
    return _fetch_amount(yr, "second_generation_leasing_costs")


def get_other_deferred_leasing_costs(year: Union[int, str]) -> int:
    """Return the dollar amount (in thousands) of *other deferred leasing costs* for the given year."""
    yr = int(year)
    return _fetch_amount(yr, "other_deferred_leasing_costs")


def calculate_percentage(part: Union[int, float], whole: Union[int, float]) -> str:
    """Given two numeric values, return the percentage that *part* represents of *whole* rounded to one decimal place and followed by a percent sign (e.g., '79.5%')."""
    part_val = float(part)
    whole_val = float(whole)
    if whole_val == 0:
        raise ValueError("'whole' must be non-zero to compute percentage.")
    pct = (part_val / whole_val) * 100
    return f"{pct:.1f}%"