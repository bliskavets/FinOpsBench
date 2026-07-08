import sqlite3
import random
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # Default location; the augmented generator writes here

# ---------------------------------------------------------------------------
# Low-level helper (kept private – do **not** mention in the prompt)
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[str] = None):
    """Return a read-only SQLite connection to the synthetic finance DB."""
    return sqlite3.connect(db_path or DB_PATH)

# ---------------------------------------------------------------------------
# Public tools that an autonomous agent may invoke
# ---------------------------------------------------------------------------

def list_available_years(db_path: str = DB_PATH) -> List[int]:
    """Return a sorted list of fiscal years for which any cash-flow data exists."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT year FROM fiscal_years ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def list_cash_flow_item_names(db_path: str = DB_PATH) -> List[str]:
    """Return the catalogue of cash-flow line items present in the database."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM cash_flow_items ORDER BY name;")
    items = [row[0] for row in cur.fetchall()]
    conn.close()
    return items


def get_cash_flow_item_id(item_name: str, db_path: str = DB_PATH) -> int:
    """Return the internal identifier for a cash-flow line item (helper)."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id FROM cash_flow_items WHERE name = ?;", (item_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown cash-flow item: {item_name!r}")
    return int(row[0])


def get_cash_flow_amount(year: int, item_name: str, db_path: str = DB_PATH) -> int:
    """Return the amount (in millions USD) for the requested item and year."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cfv.amount
        FROM cash_flow_values AS cfv
        JOIN fiscal_years  AS fy   ON fy.id   = cfv.year_id
        JOIN cash_flow_items AS cfi ON cfi.id  = cfv.item_id
        WHERE fy.year = ? AND cfi.name = ?;
        """,
        (year, item_name),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data for item '{item_name}' in fiscal year {year}.")
    return int(row[0])

# ---------------------------------------------------------------------------
# Generic numerical helper tools (DB-agnostic)
# ---------------------------------------------------------------------------

def calculate_percentage_change(old_value: float, new_value: float, decimals: int = 2) -> float:
    """Calculate percentage change from *old_value* to *new_value* (rounded)."""
    if old_value == 0:
        raise ZeroDivisionError("Baseline value is zero – cannot compute percentage change.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, decimals)


def format_percentage(value: float) -> str:
    """Format a numeric percentage with sign and trailing % symbol.

    Examples
    --------
    >>> format_percentage(-10)
    '-10%'
    >>> format_percentage(5.5)
    '+5.5%'
    """
    if value == int(value):
        num = str(int(value))
    else:
        num = str(value)
    sign = '' if value < 0 else '+'
    return f"{sign}{num}%"

# ---------------------------------------------------------------------------
# Distractor / convenience tools (these are *not* required for solving the task
# but may look appealing to a naïve agent).
# ---------------------------------------------------------------------------

def get_random_cash_flow_amount(year: int, db_path: str = DB_PATH) -> int:
    """Return *some* random cash-flow figure for the chosen year (distractor)."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount FROM cash_flow_values AS cfv
        JOIN fiscal_years AS fy ON fy.id = cfv.year_id
        WHERE fy.year = ?;
        """,
        (year,),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    if not rows:
        raise ValueError(f"No data available for fiscal year {year}.")
    return random.choice(rows)
