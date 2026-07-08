import sqlite3
from typing import Dict, List, Optional

"""
Tools for the *augmented* synthetic database produced by
`synthetic_db_generator_augmented.py`.

The API purposefully decomposes the retrieval & arithmetic steps into multiple
fine-grained tools so that an agent has to orchestrate a multi-hop plan.
Several extra / decoy tools are included to enlarge the search space.
"""

DB_PATH = "synthetic_finance.db"  # default location for the augmented DB

# ---------------------------------------------------------------------------
#                              Low-level helper
# ---------------------------------------------------------------------------

def _get_conn(db_path: Optional[str] = None):
    """Return a *read-only* SQLite connection to the synthetic DB."""
    path = db_path or DB_PATH
    # URI mode allows us to enforce read-only access (`mode=ro`).
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
#                                 Core tools
# ---------------------------------------------------------------------------

def fetch_metric_id(metric_name: str, db_path: Optional[str] = None) -> int:
    """Return the internal metric_id associated to the supplied *metric_name*.

    Example
    -------
    >>> fetch_metric_id("operating_expenses")  # → 1 (for instance)
    """
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM metrics WHERE name = ?;", (metric_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric_name}' not found in database.")
        return int(row[0])


def fetch_quarterly_amounts(metric_name: str, year: int, db_path: Optional[str] = None) -> Dict[str, float]:
    """Return a mapping quarter → amount_millions for the given metric / year.

    Quarters are the literal strings stored in the DB ("Q1", "Q2", …).
    """
    metric_id = fetch_metric_id(metric_name, db_path)
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fp.quarter, mv.amount_millions
            FROM fiscal_periods AS fp
            JOIN metric_values AS mv ON fp.id = mv.period_id
            WHERE fp.year = ?
              AND mv.metric_id = ?;
            """,
            (year, metric_id),
        )
        rows = cur.fetchall()
        if not rows:
            raise ValueError(
                f"No quarterly data for metric '{metric_name}' in year {year}."
            )
        # Build dict {quarter: amount}
        return {q: float(amt) for q, amt in rows}


def sum_amounts(amounts: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers (helper tool)."""
    return float(round(sum(amounts), 2))


def convert_millions_to_billions(amount_millions: float) -> float:
    """Convert *millions* of USD to *billions* (rounded to 2 decimals)."""
    return round(amount_millions / 1000.0, 2)


def fetch_growth_rate(metric_name: str, from_year: int, to_year: int, db_path: Optional[str] = None) -> float:
    """Return the growth-percentage for *metric_name* from `from_year` → `to_year`."""
    metric_id = fetch_metric_id(metric_name, db_path)
    with _get_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT growth_percent
            FROM growth_factors
            WHERE metric_id = ? AND from_year = ? AND to_year = ?;
            """,
            (metric_id, from_year, to_year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No growth data for '{metric_name}' {from_year}→{to_year} in DB."
            )
        return float(row[0])


def compute_previous_year_amount(current_amount_bil: float, growth_percent: float) -> float:
    """Given *current_amount_bil* and growth-percent, compute the prior year amount.

    Returned value is rounded to *two* decimal places (billions).
    """
    factor = 1 + (growth_percent / 100.0)
    return round(current_amount_bil / factor, 2)

# ---------------------------------------------------------------------------
#                             Distractor / decoy tools
# ---------------------------------------------------------------------------

def fetch_net_income_quarterly(year: int, db_path: Optional[str] = None) -> Dict[str, float]:
    """Return net-income per quarter (millions) – *not* needed for the target task."""
    return fetch_quarterly_amounts("net_income", year, db_path)


def fetch_total_revenue_growth(from_year: int, to_year: int, db_path: Optional[str] = None) -> float:
    """Return the growth % for total revenue – included only as a distraction."""
    return fetch_growth_rate("total_revenue", from_year, to_year, db_path)
