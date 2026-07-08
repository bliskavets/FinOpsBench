"""tools_augmented.py

High-level helper utilities ("tools") that an agent can invoke in order to
retrieve information from the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

Design goals:
1. Expose only business-level concepts – NOT raw SQL.
2. Keep the surface generic so that an agent must understand what to fetch.
3. Offer a few extra / irrelevant helpers to enlarge the search space and make
   the environment harder.

All monetary amounts are expressed in millions of USD, exactly as they appear
in the source disclosure excerpt that motivated the synthetic data set.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Module-level constants & low-level helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

DB_PATH = Path("synthetic_finance.db")  # default file name used by the generator


def _open_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:  # noqa: D401
    """Open a read-only SQLite connection (helper, not exposed)."""
    # The immutable=1 flag keeps things strictly read-only (requires SQLite ≥3.32)
    return sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)


def _fetch_one(query: str, params: tuple) -> Optional[float]:
    """Utility wrapper that fetches a single scalar (or None)."""
    with _open_conn() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these are the ONLY callables an agent can invoke
# Each tool **must** have a docstring describing its purpose and parameters.
# ---------------------------------------------------------------------------


def list_years_with_data() -> List[int]:
    """Return a list of fiscal years for which the database contains any payment data."""
    query = "SELECT DISTINCT fiscal_year FROM years ORDER BY fiscal_year"
    with _open_conn() as conn:
        cur = conn.execute(query)
        return [row[0] for row in cur.fetchall()]


def list_categories_for_year(year: int) -> List[str]:
    """Return all payment category names that appear for the given fiscal year.

    This call includes core categories (e.g. deferred_acquisition_payments) *and*
    noise categories to increase the reasoning space.
    """
    query = (
        """
        SELECT c.name
        FROM payments p
        JOIN years   y ON y.id = p.year_id
        JOIN categories c ON c.id = p.category_id
        WHERE y.fiscal_year = ?
        UNION
        SELECT adjustment_type AS name
        FROM adjustments a
        JOIN years y ON y.id = a.year_id
        WHERE y.fiscal_year = ?
        """
    )
    with _open_conn() as conn:
        cur = conn.execute(query, (year, year))
        return [row[0] for row in cur.fetchall()]


def get_payment_amount(year: int, category_name: str) -> float:
    """Return the *payment* amount for the specified category in the given year.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g. 2013)
    category_name : str
        Textual category identifier (e.g. "deferred_acquisition_payments", "total").
        The lookup is *case-sensitive* and spaces/underscores must match the DB value.
    """
    # Step 1 – resolve IDs inside the DB so we do not leak schema details
    query = (
        """
        SELECT p.amount
        FROM payments p
        JOIN years y       ON y.id = p.year_id
        JOIN categories c  ON c.id = p.category_id
        WHERE y.fiscal_year = ? AND c.name = ?
        """
    )
    amount = _fetch_one(query, (year, category_name))
    if amount is None:
        raise ValueError(
            f"No payment record found for year={year}, category='{category_name}'."
        )
    return float(amount)


def get_adjustment_amount(year: int, adjustment_type: str) -> float:
    """Return the adjustment amount for the given type in the specified year.

    The database stores negative numbers for expense-type adjustments.
    """
    query = (
        """
        SELECT a.amount
        FROM adjustments a
        JOIN years y ON y.id = a.year_id
        WHERE y.fiscal_year = ? AND a.adjustment_type = ?
        """
    )
    amount = _fetch_one(query, (year, adjustment_type))
    if amount is None:
        raise ValueError(
            f"No adjustment record found for year={year}, type='{adjustment_type}'."
        )
    return float(amount)


def get_core_categories() -> List[str]:
    """Return a list of category names flagged as *core* business metrics."""
    query = "SELECT name FROM categories WHERE is_core = 1 ORDER BY name"
    with _open_conn() as conn:
        cur = conn.execute(query)
        return [row[0] for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# Convenience math helpers – NOT DB-specific but handy for agents
# ---------------------------------------------------------------------------


def compute_percentage(part: float, whole: float, decimals: int = 1) -> str:  # noqa: D401
    """Return `part / whole * 100` formatted as a human-readable percentage string.

    Example
    -------
    >>> compute_percentage(26.0, 45.8, 1)
    '56.8%'
    """
    if whole == 0:
        raise ValueError("Cannot compute percentage – divisor is zero.")
    pct_val = round((part / whole) * 100, decimals)
    return f"{pct_val:.{decimals}f}%"
