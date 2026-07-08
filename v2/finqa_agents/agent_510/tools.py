import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# -----------------------------
# Helper to open a read-only DB connection
# -----------------------------

def _get_connection(db_path: str = DB_PATH):
    """Return a SQLite connection to the synthetic finance database (read-only)."""
    # URI makes the database read-only which guarantees tools cannot mutate the data
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# -----------------------------
# Finance domain tools
# -----------------------------

def get_free_cash_flow_millions(year: int) -> Optional[float]:
    """Return the company's free cash flow for the given year (in millions of USD).

    Example: get_free_cash_flow_millions(2012) → 1382.0
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT free_cash_flow_millions FROM free_cash_flow WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def get_planned_capital_investment_billions(year: int) -> Optional[float]:
    """Return the planned capital investments for the specified fiscal year (in billions of USD).

    Example: get_planned_capital_investment_billions(2013) → 3.6
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT planned_investment_billions FROM capital_investments_plan WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def convert_millions_to_billions(amount_millions: float) -> float:
    """Convert dollar amount from millions to billions.

    1,000 million = 1 billion.
    """
    return amount_millions / 1000.0


def calculate_percentage(numerator: float, denominator: float) -> float:
    """Return what percentage the numerator represents of the denominator.

    The formula is (numerator / denominator) * 100.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when calculating percentage.")
    return (numerator / denominator) * 100.0


# A registry that agentic frameworks can inspect automatically.
TOOLS = [
    get_free_cash_flow_millions,
    get_planned_capital_investment_billions,
    convert_millions_to_billions,
    calculate_percentage,
]