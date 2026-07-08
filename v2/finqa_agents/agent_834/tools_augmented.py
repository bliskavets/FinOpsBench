import sqlite3
from typing import List, Dict

"""
Augmented toolset for interacting with the synthetic_finance.db that was
created by synthetic_db_generator_augmented.py.

Compared with the minimal toolset, the schema is richer, therefore the tools
work through the normalised tables (years / categories / expenditures) and
provide higher-level abstractions to the agent.  Direct access to raw SQL is
NOT exposed.
"""

DB_PATH = "synthetic_finance.db"  # default location

# ---------------------------------------------------------------------------
# INTERNAL HELPERS (not exposed as tools)                                     
# ---------------------------------------------------------------------------

def _connect(db_path: str = DB_PATH):
    """Open a SQLite connection in read-only mode."""
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _get_year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.execute("SELECT id FROM years WHERE fiscal_year = ?;", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Year {year} not found in database")
    return row[0]


def _get_category_id(conn: sqlite3.Connection, category: str) -> int:
    cur = conn.execute("SELECT id FROM categories WHERE LOWER(name) = LOWER(?);", (category,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category '{category}' not found in database")
    return row[0]

# ---------------------------------------------------------------------------
# PUBLIC TOOLS                                                                
# ---------------------------------------------------------------------------

def list_years(db_path: str = DB_PATH) -> List[int]:
    """Return the list of fiscal years available in the database (ascending)."""
    with _connect(db_path) as conn:
        cur = conn.execute("SELECT fiscal_year FROM years ORDER BY fiscal_year ASC;")
        return [row[0] for row in cur.fetchall()]


def get_recurring_categories(db_path: str = DB_PATH) -> List[str]:
    """Return the names of categories that are flagged as recurring."""
    with _connect(db_path) as conn:
        cur = conn.execute("SELECT name FROM categories WHERE is_recurring = 1 ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]


def get_non_recurring_categories(db_path: str = DB_PATH) -> List[str]:
    """Return the names of categories that are NOT recurring (distractor)."""
    with _connect(db_path) as conn:
        cur = conn.execute("SELECT name FROM categories WHERE is_recurring = 0 ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]


def get_amount_for_category(year: int, category: str, db_path: str = DB_PATH) -> float:
    """Return the amount (USD) spent on a specific category in a given year."""
    with _connect(db_path) as conn:
        year_id = _get_year_id(conn, year)
        cat_id = _get_category_id(conn, category)
        cur = conn.execute(
            """
            SELECT amount
            FROM expenditures
            WHERE year_id = ? AND category_id = ?
            ORDER BY id ASC
            LIMIT 1;-- there is exactly one truthful row; noise rows possible for distractors
            """,
            (year_id, cat_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No expenditure data for year {year}, category '{category}'")
        return float(row[0])


def get_recurring_expenditures_for_year(year: int, db_path: str = DB_PATH) -> Dict[str, float]:
    """Return a mapping {category_name: amount} for all recurring categories in the specified year."""
    with _connect(db_path) as conn:
        year_id = _get_year_id(conn, year)
        cur = conn.execute(
            """
            SELECT c.name, e.amount
            FROM expenditures e
            JOIN categories c   ON e.category_id = c.id
            WHERE e.year_id = ? AND c.is_recurring = 1
            """,
            (year_id,),
        )
        return {name: float(amount) for name, amount in cur.fetchall()}


def get_total_recurring_expenditure_for_year(year: int, db_path: str = DB_PATH) -> float:
    """Return the total amount of all recurring capital expenditures in a year."""
    with _connect(db_path) as conn:
        year_id = _get_year_id(conn, year)
        cur = conn.execute(
            """
            SELECT SUM(e.amount)
            FROM expenditures e
            JOIN categories c ON e.category_id = c.id
            WHERE e.year_id = ? AND c.is_recurring = 1;
            """,
            (year_id,),
        )
        total = cur.fetchone()[0]
        if total is None:
            raise ValueError(f"Could not compute recurring total for year {year}")
        return float(total)

# ---------------------------------------------------------------------------
# Distractor / bonus tools (not required to get the correct answer)           
# ---------------------------------------------------------------------------

def get_total_non_recurring_expenditure_for_year(year: int, db_path: str = DB_PATH) -> float:
    """Return the total amount of NON-recurring expenditures for the specified year."""
    with _connect(db_path) as conn:
        year_id = _get_year_id(conn, year)
        cur = conn.execute(
            """
            SELECT SUM(e.amount)
            FROM expenditures e
            JOIN categories c ON e.category_id = c.id
            WHERE e.year_id = ? AND c.is_recurring = 0;
            """,
            (year_id,),
        )
        val = cur.fetchone()[0]
        return float(val) if val is not None else 0.0
