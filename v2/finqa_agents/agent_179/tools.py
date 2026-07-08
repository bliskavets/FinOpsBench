import sqlite3
from typing import Tuple

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# -------------------------------------------------------------
# Low-level helper (internal use only)
# -------------------------------------------------------------

def _fetch_single_row(year: int, category: str):
    """Return the single grant_info row that matches *year* and *category*.

    If no row or more than one row is found an exception is raised – this keeps
    the public‐facing tools simple and deterministic for the agent.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT fair_value_million, vesting_low_years, vesting_high_years
        FROM grant_info
        WHERE grant_year = ? AND grant_category = ?
        """,
        (year, category),
    )
    rows = cur.fetchall()
    conn.close()

    if len(rows) == 0:
        raise ValueError(f"No grant record found for year={year} category='{category}'.")
    if len(rows) > 1:
        raise ValueError(
            f"Expected exactly one row for year={year} category='{category}', found {len(rows)}."
        )
    return rows[0]  # (fair_value_million, vesting_low_years, vesting_high_years)

# -------------------------------------------------------------
# Public tools (the agent can call these)
# -------------------------------------------------------------

def get_total_fair_value(year: int, category: str) -> float:
    """Return the total grant-date fair value (in millions of dollars).

    Example: get_total_fair_value(2017, "restricted_stock_and_rsu") ⟶ 58.7
    """
    fair_value_mil, _, _ = _fetch_single_row(year, category)
    return fair_value_mil


def get_vesting_year_range(year: int, category: str) -> Tuple[int, int]:
    """Return the lower and upper bounds (in years) of the vesting period.

    Example: get_vesting_year_range(2017, "restricted_stock_and_rsu") ⟶ (2, 4)
    """
    _, low, high = _fetch_single_row(year, category)
    return int(low), int(high)
