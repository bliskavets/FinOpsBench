import sqlite3
from typing import List, Optional

"""
Augmented tools layer
=====================
These functions provide controlled, human-readable access to the augmented
synthetic_finance.db.  **No raw SQL access is exposed to an agent** – every
query is wrapped in a descriptive function.

Available high-level groups of tools
------------------------------------
1. Category & sector exploration
   • list_categories_by_sector(sector)
   • get_sector_for_category(category_name)

2. Yearly revenue retrieval (main path for the task)
   • list_available_years_for_category(category_name)
   • get_yearly_revenue(category_name, year)

3. Quarterly revenue retrieval (distractor, not required)
   • get_quarterly_revenue(category_name, year, quarter)
   • list_quarters()

4. Misc macro data (pure distraction)
   • get_macro_metric(year, metric)

5. Generic maths helper
   • compute_average(values)
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal SQL helpers (NOT exported)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: tuple = ()) -> Optional[tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---------------------------------------------------------------------------
# 1. Category & sector exploration
# ---------------------------------------------------------------------------

def list_categories_by_sector(sector: str) -> List[str]:
    """Return all revenue category names that belong to a given high-level sector."""
    rows = _fetchall(
        "SELECT name FROM revenue_categories WHERE LOWER(sector) = LOWER(?) ORDER BY name ASC",
        (sector,),
    )
    return [r[0] for r in rows]


def get_sector_for_category(category_name: str) -> Optional[str]:
    """Fetch the sector string for the provided revenue category."""
    row = _fetchone(
        "SELECT sector FROM revenue_categories WHERE LOWER(name) = LOWER(?)",
        (category_name,),
    )
    return row[0] if row else None

# ---------------------------------------------------------------------------
# 2. Yearly revenue retrieval
# ---------------------------------------------------------------------------

def list_available_years_for_category(category_name: str) -> List[int]:
    """Return sorted list of fiscal years for which yearly revenue is recorded."""
    rows = _fetchall(
        """
        SELECT yr.fiscal_year
        FROM yearly_revenues AS yr
        JOIN revenue_categories AS rc ON rc.category_id = yr.category_id
        WHERE LOWER(rc.name) = LOWER(?)
        GROUP BY yr.fiscal_year
        ORDER BY yr.fiscal_year ASC
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def get_yearly_revenue(category_name: str, year: int) -> Optional[float]:
    """Return the yearly revenue (in millions) for the given category and year."""
    row = _fetchone(
        """
        SELECT yr.amount_million
        FROM yearly_revenues AS yr
        JOIN revenue_categories AS rc ON rc.category_id = yr.category_id
        WHERE LOWER(rc.name) = LOWER(?) AND yr.fiscal_year = ?
        """,
        (category_name, year),
    )
    return row[0] if row else None

# ---------------------------------------------------------------------------
# 3. Quarterly revenue retrieval (not needed, but provided for realism)
# ---------------------------------------------------------------------------

def list_quarters() -> List[str]:
    """Return the canonical list of fiscal quarters."""
    return ["Q1", "Q2", "Q3", "Q4"]


def get_quarterly_revenue(category_name: str, year: int, quarter: str) -> Optional[float]:
    """Return quarterly revenue for a given category/year/quarter (in millions)."""
    quarter = quarter.upper()
    if quarter not in list_quarters():
        raise ValueError("Quarter must be one of 'Q1', 'Q2', 'Q3', 'Q4'.")

    row = _fetchone(
        """
        SELECT qr.amount_million
        FROM quarterly_revenues AS qr
        JOIN yearly_revenues AS yr ON yr.rev_id = qr.rev_id
        JOIN revenue_categories AS rc ON rc.category_id = yr.category_id
        WHERE LOWER(rc.name) = LOWER(?)
          AND yr.fiscal_year = ?
          AND qr.quarter = ?
        """,
        (category_name, year, quarter),
    )
    return row[0] if row else None

# ---------------------------------------------------------------------------
# 4. Misc macro data (distractor)
# ---------------------------------------------------------------------------

def get_macro_metric(year: int, metric: str) -> Optional[float]:
    """Return a macro-economic metric (if present). Example metrics: 'GDP_GROWTH'."""
    row = _fetchone(
        "SELECT value FROM meta_financials WHERE year = ? AND UPPER(metric) = UPPER(?)",
        (year, metric),
    )
    return row[0] if row else None

# ---------------------------------------------------------------------------
# 5. Generic maths helper
# ---------------------------------------------------------------------------

def compute_average(values: List[float]) -> Optional[float]:
    """Compute the arithmetic mean of a list of numeric values. Returns None for empty list."""
    return sum(values) / len(values) if values else None
