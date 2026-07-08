import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper (internal) – open connection (each tool uses its own short-lived conn)
# ---------------------------------------------------------------------------

def _connect():
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tool functions – these are the ONLY interface exposed to the agent
# ---------------------------------------------------------------------------

def find_fiscal_years_with_description_substrings(substrings: List[str]) -> List[int]:
    """Return every fiscal year whose drivers/description text contains *all* of
    the provided substrings (case-insensitive).

    Example use case: identify the fiscal year that mentions both
    "cereal partners worldwide (cpw)" and "unfavorable foreign currency exchange
    from hdj" in its narrative so that the earnings figure for that year (and
    its predecessor) can be fetched in subsequent tool calls.
    """
    if not substrings:
        return []

    conn = _connect()
    cur = conn.cursor()

    # Build a simple LIKE chain that ensures every substring is present.
    # For safety use parameters; construct WHERE with multiple AND clauses.
    where_clauses = ["LOWER(drivers) LIKE ?" for _ in substrings]
    sql = (
        "SELECT fiscal_year FROM joint_venture_after_tax_earnings WHERE "
        + " AND ".join(where_clauses)
    )
    params = [f"%{s.lower()}%" for s in substrings]
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_after_tax_earnings(year: int) -> Optional[float]:
    """Return the after-tax earnings (in millions) for the specified fiscal year.
    If the year is not present, returns None.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT earnings_million FROM joint_venture_after_tax_earnings WHERE fiscal_year = ?",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_previous_fiscal_year(year: int) -> Optional[int]:
    """Return the fiscal year immediately preceding the supplied year, **only if**
    that year exists in the database. Otherwise returns None."""
    prev_year = year - 1
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT 1 FROM joint_venture_after_tax_earnings WHERE fiscal_year = ?",
        (prev_year,),
    )
    exists = cur.fetchone() is not None
    conn.close()
    return prev_year if exists else None


def calculate_percentage_change(current_value: float, previous_value: float) -> float:
    """Utility tool: compute the percentage change from *previous_value* to
    *current_value* (i.e., (current-prev)/prev * 100). Negative results indicate
    a reduction."""
    if previous_value == 0:
        raise ValueError("Previous value cannot be zero for percentage change calculation.")
    return (current_value - previous_value) / previous_value * 100.0
