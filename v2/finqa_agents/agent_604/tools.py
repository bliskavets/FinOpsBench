import sqlite3
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

# -------------------------------
# Low-level helper
# -------------------------------

def _fetch_one(query: str, params: tuple):
    """Internal helper that runs a SELECT query and returns the first row.
    It automatically connects to the local SQLite database defined by DB_PATH.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file {DB_PATH} not found. Run synthetic_db_generator.py first."
        )

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row

# ---------------------------------------------------------------------------
# Public tools – these are the ONLY entry points the agent will be allowed to
# call.  Each has a clear, human-readable name and a short docstring.
# ---------------------------------------------------------------------------

def get_total_shares_repurhased_in_millions(fiscal_year: int, fiscal_quarter: str) -> float:
    """Return the total number of shares (in millions) repurchased for a given fiscal year and quarter."""
    row = _fetch_one(
        """
        SELECT shares_million FROM repurchases
         WHERE fiscal_year = ?
           AND fiscal_quarter = ?
        """,
        (fiscal_year, fiscal_quarter),
    )

    if row is None:
        raise ValueError("No repurchase record found for the specified period.")

    return row[0]


def get_total_cost_of_repurhased_shares_in_millions(fiscal_year: int, fiscal_quarter: str) -> float:
    """Return the aggregate cost (in millions of USD) spent on share repurchases for a given fiscal year and quarter."""
    row = _fetch_one(
        """
        SELECT cost_million FROM repurchases
         WHERE fiscal_year = ?
           AND fiscal_quarter = ?
        """,
        (fiscal_year, fiscal_quarter),
    )

    if row is None:
        raise ValueError("No repurchase record found for the specified period.")

    return row[0]


def compute_average_price_per_share(shares_in_millions: float, cost_in_millions: float) -> float:
    """Compute the average price per share given totals expressed in millions.

    The function converts both values from *millions* to absolute numbers and
    returns the average price per single share (in USD).
    """
    total_shares = shares_in_millions * 1_000_000
    total_cost = cost_in_millions * 1_000_000

    if total_shares == 0:
        raise ZeroDivisionError("Share count is zero; cannot divide by zero.")

    return total_cost / total_shares
