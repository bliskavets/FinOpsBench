import sqlite3
from typing import List, Tuple, Optional

"""
Augmented Tools Layer
=====================
These tools provide **limited, well-defined** access to the augmented
`synthetic_finance.db` built by `synthetic_db_generator_augmented.py`.
The schema is normalised, therefore an agent generally needs more than one
call to arrive at a final figure.  Functions intentionally expose only small
pieces of information so that multi-hop reasoning is required.

Schema reminder (read-only):
    years(year_id, calendar_year)
    categories(category_id, name, broad_class)
    tdr_metrics(metric_id, category_id, year_id, amount_mn)

All helper functions that touch SQLite directly are kept **private** (leading
underscore) and are *not* intended to be used by the agent.
"""

DB_PATH = "synthetic_finance.db"  # default; can be overwritten from outside


def set_db_path(path: str):
    """Redirect all subsequent calls to a different SQLite database file."""
    global DB_PATH
    DB_PATH = path

# ---------------------------------------------------------------------------
# Low-level helpers (private)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()

# ---------------------------------------------------------------------------
# Public tools exposed to an agent
# ---------------------------------------------------------------------------

def list_all_category_names() -> List[str]:
    """Return *all* unique category names present in the database."""
    rows = _fetchall("SELECT name FROM categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def filter_categories_by_keyword(keyword: str) -> List[str]:
    """Return category names that **contain** the given keyword (case-insensitive)."""
    rows = _fetchall(
        "SELECT name FROM categories WHERE LOWER(name) LIKE LOWER(?) ORDER BY name ASC;",
        (f"%{keyword}%",),
    )
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Translate a human-readable category name into its internal `category_id`."""
    row = _fetchone(
        "SELECT category_id FROM categories WHERE LOWER(name)=LOWER(?);",
        (category_name,),
    )
    if row is None:
        raise ValueError(f"Unknown category: {category_name}")
    return int(row[0])


def get_year_id(calendar_year: int) -> int:
    """Translate a calendar year (e.g. 2013) into its internal `year_id`."""
    row = _fetchone(
        "SELECT year_id FROM years WHERE calendar_year=?;",
        (calendar_year,),
    )
    if row is None:
        raise ValueError(f"Unknown calendar year: {calendar_year}")
    return int(row[0])


def list_years_for_category(category_name: str) -> List[int]:
    """Return a sorted list of *calendar* years that have data for the given category."""
    rows = _fetchall(
        """
        SELECT y.calendar_year
        FROM tdr_metrics m
        JOIN categories c  ON c.category_id = m.category_id
        JOIN years      y  ON y.year_id      = m.year_id
        WHERE LOWER(c.name) = LOWER(?)
        ORDER BY y.calendar_year ASC;
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def get_amount_by_ids(category_id: int, year_id: int) -> float:
    """Return the numeric amount (in millions) for the given IDs."""
    row = _fetchone(
        "SELECT amount_mn FROM tdr_metrics WHERE category_id=? AND year_id=?;",
        (category_id, year_id),
    )
    if row is None:
        raise ValueError(f"No metric for category_id={category_id}, year_id={year_id}")
    return float(row[0])


def compute_absolute_change_by_ids(category_id: int, year_id_a: int, year_id_b: int) -> float:
    """Return |amount(year_id_b) ‑ amount(year_id_a)| for the given IDs."""
    amt_a = get_amount_by_ids(category_id, year_id_a)
    amt_b = get_amount_by_ids(category_id, year_id_b)
    return abs(amt_b - amt_a)
