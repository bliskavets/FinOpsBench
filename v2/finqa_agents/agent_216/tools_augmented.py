import sqlite3
from functools import lru_cache
from typing import List

DB_PATH = "synthetic_finance.db"  # database created by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helpers – NOT exposed to the agent directly
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _get_connection():
    """Return a cached SQLite connection (read-only access)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@lru_cache(maxsize=None)
def _get_fiscal_year_id(year: int) -> int:
    cur = _get_connection().execute(
        "SELECT id FROM fiscal_year WHERE year_number = ?;", (year,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Fiscal year {year} not found in DB.")
    return int(row["id"])


# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------

def list_liquidity_categories(year: int) -> List[str]:
    """Return a list of liquidity categories (e.g. cash, cash_equivalents …)
    that exist for the specified fiscal year.
    Example: list_liquidity_categories(2006) -> ["cash", "cash_equivalents", "marketable_securities"]
    """
    fy_id = _get_fiscal_year_id(year)
    cur = _get_connection().execute(
        """
        SELECT DISTINCT category
        FROM liquidity_breakdown
        WHERE fiscal_year_id = ?
        ORDER BY category;
        """,
        (fy_id,),
    )
    return [row["category"] for row in cur.fetchall()]


def get_liquidity_amount_for_year_and_category(year: int, category: str) -> float:
    """Return the amount (in million USD) stored for the given category and year.
    Example: get_liquidity_amount_for_year_and_category(2005, "cash") -> 150.0
    """
    fy_id = _get_fiscal_year_id(year)
    cur = _get_connection().execute(
        """
        SELECT amount_musd
        FROM liquidity_breakdown
        WHERE fiscal_year_id = ? AND category = ?;
        """,
        (fy_id, category),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Category '{category}' not found for fiscal year {year}. Available: {list_liquidity_categories(year)}"
        )
    return float(row["amount_musd"])


def compute_sum(values: List[float]) -> float:
    """Return the arithmetic sum of all numeric values in the list provided."""
    return float(sum(values))


def calculate_percent_change(new_value: float, old_value: float, decimals: int = 1) -> str:
    """Compute percent change from old_value to new_value.
    The returned string is rounded to the specified number of decimals and suffixed with '%'.
    Example: calculate_percent_change(761.8, 407.5) -> "86.9%"
    """
    if old_value == 0:
        raise ValueError("old_value must be non-zero to compute percent change.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{round(pct, decimals):.{decimals}f}%"

# ---------------------------------------------------------------------------
# Additional (noise) tools – these are not required to solve the task but may
# look appealing to an uninformed agent.
# ---------------------------------------------------------------------------

def get_capital_raises_total_for_year(year: int) -> float:
    """Return the total amount (in million USD) of capital raises that occurred within the given calendar year."""
    start = f"{year}-01-01"
    end = f"{year}-12-31"
    cur = _get_connection().execute(
        """
        SELECT SUM(amount_musd) AS total
        FROM capital_raises
        WHERE raise_date BETWEEN ? AND ?;
        """,
        (start, end),
    )
    row = cur.fetchone()
    return float(row["total"] or 0.0)


def get_key_ratio(year: int, ratio_name: str) -> float:
    """Return the value of a requested key financial ratio for the given year.
    Example: get_key_ratio(2006, "current_ratio") -> 2.31 (synthetic)
    """
    cur = _get_connection().execute(
        """
        SELECT value
        FROM key_ratios
        WHERE year = ? AND ratio_name = ?;
        """,
        (year, ratio_name),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Ratio '{ratio_name}' not found for year {year}.")
    return float(row["value"])


# Registry of all public tools (names -> callables) -------------------------
TOOLS = {
    "list_liquidity_categories": list_liquidity_categories,
    "get_liquidity_amount_for_year_and_category": get_liquidity_amount_for_year_and_category,
    "compute_sum": compute_sum,
    "calculate_percent_change": calculate_percent_change,
    # noise helpers
    "get_capital_raises_total_for_year": get_capital_raises_total_for_year,
    "get_key_ratio": get_key_ratio,
}
