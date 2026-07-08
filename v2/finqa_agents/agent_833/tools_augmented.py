import sqlite3
from typing import List, Tuple, Optional

"""
Extended TOOLSET for the augmented synthetic-finance environment.
All helpers talk to the SQLite database produced by
``synthetic_db_generator_augmented.py`` (default name ``synthetic_finance.db``).

The goal is to expose sufficiently granular abstractions so that an intelligent
agent has to chain several of them together to arrive at the final numerical
answer.  Some additional, non-essential helpers are provided to raise the
branching factor of the search space (possible "traps").
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level internal helpers (NOT meant to be called by the agent directly)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run *query* against the DB and return all rows (as tuples)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_all_companies() -> List[str]:
    """Return the list of all ticker symbols present in the *companies* table."""
    rows = _fetchall("SELECT symbol FROM companies ORDER BY symbol")
    return [r[0] for r in rows]


def get_company_name(symbol: str) -> str:
    """Lookup the human-readable company name for *symbol* (e.g., "LMT" → "Lockheed Martin Corporation")."""
    row = _fetchone("SELECT company_name FROM companies WHERE symbol = ?", (symbol,))
    if row is None:
        raise ValueError(f"Unknown symbol: {symbol}")
    return row[0]


def get_company_sector(symbol: str) -> str:
    """Return the sector/industry classification for the given ticker."""
    row = _fetchone("SELECT sector FROM companies WHERE symbol = ?", (symbol,))
    if row is None:
        raise ValueError(f"Unknown symbol: {symbol}")
    return row[0]


def get_quarterly_dividends(symbol: str, year: int) -> List[float]:
    """Fetch the per-share dividend amounts for **each quarter** in *year* for *symbol*.

    The returned list is ordered from Q1 … Q4.  If a quarter is missing, it will
    be skipped – agents should be prepared to handle a list shorter than 4
    elements (although for the curated LMT data all four values exist).
    """
    rows = _fetchall(
        """
        SELECT quarter, dividend_per_share
        FROM dividend_payments
        WHERE company_symbol = ? AND year = ?
        ORDER BY quarter
        """,
        (symbol, year),
    )
    return [val for _q, val in rows]


def calculate_total_dividends(values: List[float]) -> float:
    """Sum a list of numeric dividend figures (helper arithmetic tool)."""
    return round(sum(values), 4)  # keep more precision internally


def calculate_percentage_change(new_value: float, old_value: float, decimals: int = 1) -> float:
    """Compute (new − old) / old × 100, rounded to *decimals* decimal places."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot calculate change from a zero baseline.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, decimals)


def format_as_percentage(value: float, trailing_symbol: bool = True) -> str:
    """Format *value* as a percentage string (optionally appending the % sign)."""
    return f"{value}%" if trailing_symbol else f"{value}"

# ---------------------------------------------------------------------------
# Distractor / non-essential helpers (increase search space)
# ---------------------------------------------------------------------------

def get_stock_split_history(symbol: str) -> List[Tuple[str, str]]:
    """Return a list of (split_date, split_ratio) for *symbol* – may be empty."""
    return _fetchall(
        "SELECT split_date, split_ratio FROM stock_splits WHERE company_symbol = ? ORDER BY split_date",
        (symbol,),
    )


def get_average_quarterly_dividend(symbol: str, year: int) -> float:
    """Return the average quarterly dividend for *symbol* in *year* (distractor)."""
    vals = get_quarterly_dividends(symbol, year)
    if not vals:
        raise ValueError("No dividend data available for the given inputs.")
    return round(sum(vals) / len(vals), 4)
