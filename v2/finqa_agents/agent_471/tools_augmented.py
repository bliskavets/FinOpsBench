import sqlite3
from typing import List, Tuple, Dict, Optional

"""Augmented toolset for interacting with the synthetic_finance.db database.
These helpers **abstract** the raw SQL schema so that an LLM agent works only
with meaningful, domain-oriented primitives (years, categories, groupings).

The key information needed to answer the target question (Level-3 *total* 
derivative net change for 2013) is **not** stored directly in the DB.  Instead
it can be *derived* by combining the balances of every category whose
``grouping`` column equals ``"derivative_component"`` for the given year.

Multiple tools are provided—some of them supply partial information while
others are intentionally distracting (e.g. working with the ``"other"``
grouping).  A correct chain-of-thought must therefore:
  1. Discover which categories belong to the Level-3 derivative component set.
  2. Pull each category’s beginning- and end-of-year balances for 2013.
  3. Aggregate the balances.
  4. Compute *net change* = aggregate_end − aggregate_begin.

All numbers are expressed in *millions of U.S. dollars* and may be negative
(net liabilities).
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _conn() -> sqlite3.Connection:
    """Return a new SQLite connection with FK support enabled."""
    con = sqlite3.connect(DB_PATH)
    con.execute("PRAGMA foreign_keys = ON;")
    return con

# ---------------------------------------------------------------------------
# Category discovery helpers
# ---------------------------------------------------------------------------

def list_all_categories(year: Optional[int] = None) -> List[str]:
    """Return every category that has at least one balance entry.

    Parameters
    ----------
    year : int, optional
        If provided, filter to categories that have data for *that* year only.
    """
    query = "SELECT DISTINCT c.name FROM categories AS c JOIN yearly_balances AS y ON y.category_id = c.id"
    params: Tuple = ()
    if year is not None:
        query += " WHERE y.year = ?"
        params = (year,)
    query += " ORDER BY c.name;"

    with _conn() as con:
        rows = con.execute(query, params).fetchall()
    return [r[0] for r in rows]


def list_categories_by_group(grouping: str, year: Optional[int] = None) -> List[str]:
    """Return category names that belong to a given *grouping* label.

    Parameters
    ----------
    grouping : str
        A value from the *grouping* column (e.g. "derivative_component",
        "other", etc.).  Case-insensitive.
    year : int, optional
        If supplied, further restrict to categories that have data for that
        year.  If omitted, lists regardless of year.
    """
    grouping = grouping.lower()
    query = (
        "SELECT DISTINCT c.name "
        "FROM categories AS c "
        "JOIN yearly_balances AS y ON y.category_id = c.id "
        "WHERE LOWER(c.grouping) = ?"
    )
    params: List = [grouping]
    if year is not None:
        query += " AND y.year = ?"
        params.append(year)
    query += " ORDER BY c.name;"

    with _conn() as con:
        rows = con.execute(query, tuple(params)).fetchall()
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Balance-level helpers
# ---------------------------------------------------------------------------

def get_beginning_balance(category: str, year: int) -> float:
    """Return the beginning-of-year balance (millions) for *category* & *year*."""
    sql = (
        "SELECT y.beginning_mil "
        "FROM yearly_balances AS y "
        "JOIN categories AS c ON c.id = y.category_id "
        "WHERE c.name = ? AND y.year = ?;"
    )
    with _conn() as con:
        row = con.execute(sql, (category, year)).fetchone()
    if row is None:
        raise ValueError(f"No beginning balance for category '{category}' in {year}.")
    return float(row[0])


def get_ending_balance(category: str, year: int) -> float:
    """Return the end-of-year balance (millions) for *category* & *year*."""
    sql = (
        "SELECT y.ending_mil "
        "FROM yearly_balances AS y "
        "JOIN categories AS c ON c.id = y.category_id "
        "WHERE c.name = ? AND y.year = ?;"
    )
    with _conn() as con:
        row = con.execute(sql, (category, year)).fetchone()
    if row is None:
        raise ValueError(f"No ending balance for category '{category}' in {year}.")
    return float(row[0])


def get_category_balances(category: str, year: int) -> Dict[str, float]:
    """Return both beginning and ending balances in a single call.

    Example return value::
        {"beginning": -355.0, "ending": -86.0}
    """
    return {
        "beginning": get_beginning_balance(category, year),
        "ending": get_ending_balance(category, year),
    }


def compute_net_change_for_category(category: str, year: int) -> float:
    """Convenience wrapper: ending − beginning for a single category."""
    bal = get_category_balances(category, year)
    return bal["ending"] - bal["beginning"]

# ---------------------------------------------------------------------------
# Aggregation helpers (multi-hop usage possible)
# ---------------------------------------------------------------------------

def sum_balances(categories: List[str], year: int) -> Tuple[float, float]:
    """Sum beginning and ending balances over *categories* for a given year.

    Returns (sum_begin, sum_end).
    """
    begin_total = 0.0
    end_total = 0.0
    for cat in categories:
        begin_total += get_beginning_balance(cat, year)
        end_total += get_ending_balance(cat, year)
    return begin_total, end_total


def get_group_aggregate(grouping: str, year: int) -> Dict[str, float]:
    """Aggregate balances *only* for categories with the specified grouping.

    Useful *but potentially deceptive* if the caller passes a broad grouping
    like "all" which may include noise.  Returns a dictionary::
        {"beginning": X, "ending": Y}
    """
    cats = list_categories_by_group(grouping, year)
    begin, end = sum_balances(cats, year)
    return {"beginning": begin, "ending": end}

# ---------------------------------------------------------------------------
# Misc helpers (could distract an unwary agent)
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Enumerate every year for which *any* balance data exists."""
    sql = "SELECT DISTINCT year FROM yearly_balances ORDER BY year;"
    with _conn() as con:
        rows = con.execute(sql).fetchall()
    return [int(r[0]) for r in rows]
