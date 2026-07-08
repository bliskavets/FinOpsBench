"""tools_augmented.py
-------------------------------------------------
A richer collection of helper functions that exposes *task-specific* as well
as *distractor* utilities on top of the augmented synthetic SQLite database
(created by `synthetic_db_generator_augmented.py`).

All public functions are intended to be callable by an external agent.
Each carries a concise docstring explaining its behaviour.

NOTE:  The underlying DB schema is documented inside
`synthetic_db_generator_augmented.py`; refer there for table definitions.
"""

from __future__ import annotations

import random
import sqlite3
from typing import Dict, List

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # Default path used throughout the repo

# ---------------------------------------------------------------------------
# Low-level helpers (NOT exposed)
# ---------------------------------------------------------------------------


def _open_conn() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def _fetchall_dicts(cur: sqlite3.Cursor) -> List[Dict]:
    """Convert *all* rows in *cur* into a list of dicts keyed by column name."""
    col_names = [d[0] for d in cur.description]
    return [dict(zip(col_names, row)) for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# Core, task-relevant public tools
# ---------------------------------------------------------------------------


def list_fiscal_years() -> List[int]:
    """Return all fiscal years for which contractual obligation data exist."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT fiscal_year FROM fiscal_years ORDER BY fiscal_year")
        return [row[0] for row in cur.fetchall()]


def list_available_metrics() -> List[str]:
    """Return the canonical metric identifiers (e.g. 'total', 'lt_1_year')."""
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM metrics ORDER BY display_order")
        return [row[0] for row in cur.fetchall()]


def list_contractual_categories(year: int) -> List[str]:
    """Return contractual-obligation *category* names that have data for *year*.

    The special roll-up category 'total' is included in the result set so the
    caller may decide whether or not to rely on it.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT c.name
              FROM obligations o
              JOIN categories c ON c.category_id = o.category_id
             WHERE o.fiscal_year = ?
            ORDER BY c.name
            """,
            (year,),
        )
        return [row[0] for row in cur.fetchall()]


def get_obligation_amount(category: str, metric: str, year: int) -> float:
    """Return the numeric amount *in millions of USD* for a given triple.

    Parameters
    ----------
    category : str
        Exact or case-insensitive match for the obligation category.
    metric : str
        One of the values returned by `list_available_metrics()`.
    year : int
        Fiscal year of interest (e.g. 2017).
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT o.amount_mil
              FROM obligations o
              JOIN categories c ON c.category_id = o.category_id
              JOIN metrics    m ON m.metric_id    = o.metric_id
             WHERE LOWER(c.name)  = LOWER(?)
               AND LOWER(m.name)  = LOWER(?)
               AND o.fiscal_year = ?
            """,
            (category, metric, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No data found for category='{category}', metric='{metric}', year={year}."
            )
        return float(row[0])


def compute_sum_across_categories(metric: str, year: int) -> float:
    """Return the *sum* of amounts for *all* categories (except the 'total' line).

    This function is useful if the caller wishes to compute the grand total
    independently of the pre-calculated roll-up stored under category 'total'.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(o.amount_mil)
              FROM obligations o
              JOIN categories c ON c.category_id = o.category_id
              JOIN metrics    m ON m.metric_id    = o.metric_id
             WHERE LOWER(m.name)  = LOWER(?)
               AND o.fiscal_year = ?
               AND LOWER(c.name) <> 'total'
            """,
            (metric, year),
        )
        total = cur.fetchone()[0]
        if total is None:
            raise ValueError(
                f"Unable to compute sum for metric='{metric}' in fiscal year {year}."
            )
        return float(total)


# ---------------------------------------------------------------------------
# Distractor / decoy tools (these are *not* needed for the correct answer but
# are visible to an agent and might divert it).
# ---------------------------------------------------------------------------


def get_random_interest_rate(year: int) -> float:
    """Return a fabricated average interest rate (%) for the specified year."""
    random.seed(year + 42)
    return round(random.uniform(0.5, 7.5), 2)


def get_exchange_rate(currency_code: str) -> float:
    """Return a pseudo exchange-rate versus USD (purely decorative)."""
    currencies = {
        "EUR": 1.11,
        "JPY": 0.0093,
        "GBP": 1.28,
        "CNY": 0.14,
        "CAD": 0.74,
    }
    return currencies.get(currency_code.upper(), random.uniform(0.5, 1.5))
