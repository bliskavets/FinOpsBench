import sqlite3
from typing import List, Tuple
import random

"""
A richer toolkit built on top of the augmented synthetic_finance.db schema.
All helpers are **abstractions** – no raw SQL access is exposed to the agent.
The tools are a mix of (a) necessary utilities to reach the correct answer and
(b) distracting utilities that look useful but are irrelevant for the present
question.  This design encourages multi-hop reasoning while increasing the
search space.
"""

DB_PATH = "synthetic_finance.db"

# ────────────────────────────────────────────────────────────────────────────────
# Low-level internal helpers (NOT exposed as tools) ─────────────────────────────
# ────────────────────────────────────────────────────────────────────────────────

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only SQL query and return all rows as a list of tuples."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Tuple:
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("Requested data not found in the database.")
    return rows[0]

# ────────────────────────────────────────────────────────────────────────────────
# Core tools required for the ground-truth reasoning path ───────────────────────
# ────────────────────────────────────────────────────────────────────────────────

def list_available_fiscal_years() -> List[int]:
    """Return all fiscal years that exist in the database."""
    rows = _fetchall("SELECT year FROM fiscal_years ORDER BY year;")
    return [r[0] for r in rows]


def get_interest_expense_for_quarter(year: int, quarter: int) -> float:
    """Retrieve the interest expense (in millions USD) for a specific quarter."""
    query = (
        "SELECT expense FROM interest_expense_quarterly "
        "WHERE year = ? AND quarter = ?;"
    )
    row = _fetchone(query, (year, quarter))
    return float(row[0])


def get_all_quarterly_interest_expenses(year: int) -> List[float]:
    """Return a list with the four quarterly interest expenses for the given year."""
    rows = _fetchall(
        "SELECT quarter, expense FROM interest_expense_quarterly "
        "WHERE year = ? ORDER BY quarter;",
        (year,),
    )
    if len(rows) != 4:
        raise ValueError("Expected exactly four quarters of data for the year.")
    # rows = [(1, 25.5), (2, 28.9), ...]
    return [float(r[1]) for r in rows]


def aggregate_interest_expense_for_year(year: int) -> float:
    """Sum quarterly interest expenses to derive the annual figure for a year."""
    quarterly = get_all_quarterly_interest_expenses(year)
    return round(sum(quarterly), 2)


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Generic percentage-change helper.  E.g. returns 15.5 for a 15.5 % increase."""
    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero in percentage change calculation.")
    return (new_value - old_value) / old_value * 100.0

# ────────────────────────────────────────────────────────────────────────────────
# Distraction / supplementary tools (not needed for the answer) ────────────────
# ────────────────────────────────────────────────────────────────────────────────

def get_metric_names() -> List[str]:
    """Return all distinct metric names stored in the other_metrics table."""
    rows = _fetchall("SELECT DISTINCT metric_name FROM other_metrics ORDER BY metric_name;")
    return [r[0] for r in rows]


def get_metric_value(year: int, metric_name: str) -> float:
    """Retrieve the value of an arbitrary metric for a given year (irrelevant here)."""
    row = _fetchone(
        "SELECT value FROM other_metrics WHERE year = ? AND metric_name = ?;",
        (year, metric_name),
    )
    return float(row[0])


def calculate_metric_growth(metric_name: str, year1: int, year2: int) -> float:
    """Compute percentage growth for any metric between two fiscal years."""
    val1 = get_metric_value(year1, metric_name)
    val2 = get_metric_value(year2, metric_name)
    return calculate_percentage_change(val1, val2)


def get_random_financial_tip() -> str:
    """Return a random (and completely irrelevant) financial tip."""
    tips = [
        "Diversify your investment portfolio to spread risk.",
        "Maintain an emergency fund covering 6 months of living expenses.",
        "Review your budget regularly to identify unnecessary expenses.",
        "Invest early to take advantage of compound interest.",
    ]
    return random.choice(tips)
