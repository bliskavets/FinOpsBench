import sqlite3
from typing import List, Tuple, Optional

"""
Augmented set of domain-specific tools that operate on the synthetic_finance.db
created by synthetic_db_generator_augmented.py.

All tools are thin wrappers around SQL queries – no business logic beyond basic
aggregation is embedded, so that an agent has to chain multiple tools together
(e.g. obtain the opening balance, enumerate movement categories, fetch each
movement amount, sum them, and finally compute the year-end balance).

Exposed Tools (documented below):
    list_available_years()
    get_opening_balance(year)
    list_movement_categories(year)
    get_movement_amount(year, category_code)
    get_category_description(category_code)
    get_share_repurchase_total_cost(year)          # Noise / distraction
    get_company_name()                             # Noise / distraction

NOTE:  The helper functions that actually touch SQLite (_fetch_single, etc.)
are NOT exposed to the agent.  They exist purely to avoid code repetition.
"""

DB_PATH = "synthetic_finance.db"  # default – may be monkey-patched by tests

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed)
# ---------------------------------------------------------------------------

def _fetch_single(query: str, params: tuple = ()) -> Optional[float]:
    """Execute a SELECT that returns a single scalar cell."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_list(query: str, params: tuple = ()) -> List[tuple]:
    """Execute a SELECT that may return multiple rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools – exposed to the agent
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return all fiscal years for which uncertain-tax-position data exists."""
    rows = _fetch_list("SELECT year FROM utp_beginning_balance ORDER BY year;")
    return [r[0] for r in rows]


def get_opening_balance(year: int) -> float:
    """Get the opening balance (January-1) for a given *year* in millions USD."""
    result = _fetch_single(
        "SELECT opening_balance FROM utp_beginning_balance WHERE year = ?;",
        (year,),
    )
    if result is None:
        raise ValueError(f"No opening balance found for year {year}.")
    return float(result)


def list_movement_categories(year: int) -> List[str]:
    """Return the movement category codes that have entries for the given year."""
    rows = _fetch_list(
        "SELECT DISTINCT category_code FROM utp_movements WHERE year = ? ORDER BY category_code;",
        (year,),
    )
    return [r[0] for r in rows]


def get_movement_amount(year: int, category_code: str) -> float:
    """Retrieve the total movement amount for a *category* within the *year*."""
    result = _fetch_single(
        """
        SELECT SUM(amount)
        FROM utp_movements
        WHERE year = ? AND category_code = ?;
        """,
        (year, category_code),
    )
    if result is None:
        raise ValueError(
            f"No movement entries for year {year} and category {category_code}."
        )
    return float(result)


def get_category_description(category_code: str) -> str:
    """Return human-readable description for a movement category code."""
    result = _fetch_single(
        "SELECT description FROM movement_categories WHERE code = ?;",
        (category_code,),
    )
    if result is None:
        raise ValueError(f"Unknown category code: {category_code}")
    return str(result)

# ---------------------------------------------------------------------------
# Irrelevant / noisy tools (may entice the agent off the happy path)
# ---------------------------------------------------------------------------

def get_share_repurchase_total_cost(year: int) -> Optional[float]:
    """Return the total cost of share repurchases for *year* in millions USD."""
    result = _fetch_single(
        "SELECT total_cost FROM share_repurchase_stats WHERE year = ?;",
        (year,),
    )
    return None if result is None else float(result)


def get_company_name() -> str:
    """Retrieve the company name from the meta table (irrelevant to the task)."""
    result = _fetch_single("SELECT name FROM company_meta WHERE company_id = 1;")
    return str(result) if result is not None else "Unknown Co."