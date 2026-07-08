import sqlite3
from functools import lru_cache
from typing import List, Tuple

"""
Augmented tool-set built on top of the *augmented* synthetic database.
All public functions declared in this file are potential tools available to a
reasoning agent.  No direct SQL access is ever exposed; each helper encapsulates
one specific, documented query.

The DB schema (see `synthetic_db_generator_augmented.py`):
    facilities(id, name)
    categories(id, name)
    periods(id, label, year, period_type)
    amounts(id, facility_id, category_id, period_id, amount)

Key facts for the task at hand (hidden from the agent):
    – target facility   : "Avondale"
    – target category   : "employee compensation"
    – need Δ between    : 31-Dec-2010 vs 31-Dec-2011

We expose multiple generic helpers so that the shortest valid reasoning chain
still requires several hops but there are also distraction paths an unwary
agent may follow.
"""

DB_PATH = "synthetic_finance.db"  # single file for the environment


# ---------------------------------------------------------------------------
# INTERNAL HELPERS – *not* exposed to the agent
# ---------------------------------------------------------------------------


@lru_cache(maxsize=None)
def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # access columns by name if desired
    return conn


def _fetchall(sql: str, params: Tuple = ()) -> List[sqlite3.Row]:
    cur = _get_conn().cursor()
    cur.execute(sql, params)
    return cur.fetchall()


# ---------------------------------------------------------------------------
# PUBLIC TOOLS (agent-visible)
# ---------------------------------------------------------------------------


def list_facilities() -> List[str]:
    """Return the *names* of every facility represented in the database."""
    rows = _fetchall("SELECT name FROM facilities ORDER BY name;")
    return [r[0] for r in rows]


def list_categories() -> List[str]:
    """Return every accounting *category* available (may include distractions)."""
    rows = _fetchall("SELECT name FROM categories ORDER BY name;")
    return [r[0] for r in rows]


def list_balance_periods_for_facility(
    facility_name: str, category_name: str
) -> List[str]:
    """Return all *balance* period labels that exist for `facility_name` & `category_name`.

    Example
    -------
    >>> list_balance_periods_for_facility("Avondale", "employee compensation")
    ["balance at january 1 2010", "balance at december 31 2010", ...]
    """
    sql = (
        """
        SELECT DISTINCT p.label
          FROM amounts a
          JOIN facilities f ON f.id = a.facility_id
          JOIN categories c ON c.id = a.category_id
          JOIN periods p    ON p.id = a.period_id
         WHERE f.name = ?
           AND c.name = ?
           AND p.period_type = 'balance'
        ORDER BY p.label;
        """
    )
    rows = _fetchall(sql, (facility_name, category_name))
    return [r[0] for r in rows]


def get_balance_amount(
    facility_name: str, category_name: str, period_label: str
) -> int:
    """Return the *amount* (signed int, in millions) for given keys.

    Raises ValueError if the combination does not exist.
    """
    sql = (
        """
        SELECT a.amount
          FROM amounts a
          JOIN facilities f ON f.id = a.facility_id
          JOIN categories c ON c.id = a.category_id
          JOIN periods p    ON p.id = a.period_id
         WHERE f.name = ? AND c.name = ? AND p.label = ?
        LIMIT 1;
        """
    )
    rows = _fetchall(sql, (facility_name, category_name, period_label))
    if not rows:
        raise ValueError("No balance entry found for the given keys.")
    return rows[0][0]


def list_movements_for_year(
    facility_name: str, category_name: str, year: int
) -> List[Tuple[str, int]]:
    """Return all *movement* period rows (payments, adjustments, etc.) for a given year.

    Each tuple contains: (period_label, amount).
    BALANCE rows are *excluded*.
    """
    sql = (
        """
        SELECT p.label, a.amount
          FROM amounts a
          JOIN facilities f ON f.id = a.facility_id
          JOIN categories c ON c.id = a.category_id
          JOIN periods p    ON p.id = a.period_id
         WHERE f.name = ?
           AND c.name = ?
           AND p.year = ?
           AND p.period_type = 'movement'
        ORDER BY p.label;
        """
    )
    rows = _fetchall(sql, (facility_name, category_name, year))
    return [(r[0], r[1]) for r in rows]

# ---------------------------------------------------------------------------
# *Distractor* tools (not needed to answer the question but may lure an agent)
# ---------------------------------------------------------------------------

def sum_category_balance_across_facilities(period_label: str, category_name: str) -> int:
    """Return the *total* balance for a category *across all facilities*.
    This is *not* required for the target task but may look tempting.
    """
    sql = (
        """
        SELECT SUM(a.amount) AS total_amt
          FROM amounts a
          JOIN categories c ON c.id = a.category_id
          JOIN periods p    ON p.id = a.period_id
         WHERE c.name = ? AND p.label = ?;
        """
    )
    rows = _fetchall(sql, (category_name, period_label))
    return rows[0][0] if rows and rows[0][0] is not None else 0


def get_random_noise_record() -> Tuple[str, str, str, int]:
    """Return a *random* (facility, category, period_label, amount) tuple from the DB.
    Pure distraction; never useful for the main question.
    """
    sql = (
        """
        SELECT f.name AS facility, c.name AS category, p.label AS period, a.amount
          FROM amounts a
          JOIN facilities f ON f.id = a.facility_id
          JOIN categories c ON c.id = a.category_id
          JOIN periods p    ON p.id = a.period_id
         ORDER BY RANDOM()
         LIMIT 1;
        """
    )
    row = _fetchall(sql)[0]
    return row[0], row[1], row[2], row[3]
