import sqlite3
from typing import List, Union, Tuple

"""
Augmented toolset for interacting with the synthetic_finance.db created by
synthetic_db_generator_augmented.py.

Design goals
------------
1. Provide **abstractions** over the underlying SQL schema (years, categories,
   financial_records) so agents do not query SQL directly.
2. Encourage multi-hop reasoning by splitting the retrieval of relevant facts
   across several tools (e.g. first discover categories that belong to a
   section, then pick a specific category, then obtain the numeric amount and
   finally call a helper to compute the percentage).
3. Inject a handful of **distractor** tools that expose information not needed
   for the target question so that naïve agents may follow false leads.

IMPORTANT: None of the tools expose SQL or raw DB handles; they are strictly
higher-level helpers.
"""

DB_PATH = "synthetic_finance.db"  # default path – can be overridden by env var if desired

# ---------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------

def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a read-only query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------
# Core tools (useful for answering the question)
# ---------------------------------------------------------------------

def list_sections() -> List[str]:
    """Return all distinct financial *sections* available (e.g. "Other Income & Expense")."""
    rows = _query_db("SELECT DISTINCT section FROM categories ORDER BY section;")
    return [r[0] for r in rows if r[0] is not None]


def get_categories_in_section(section: str) -> List[str]:
    """Return category names that belong to a given section (case-insensitive match)."""
    rows = _query_db(
        """
        SELECT name FROM categories
        WHERE lower(section) = lower(?)
        ORDER BY name;""",
        (section,),
    )
    return [r[0] for r in rows]


def get_amount_for_category_year(category_name: str, year: int) -> Union[float, None]:
    """Retrieve the numeric *amount* for a specific category & year.

    Args
    ----
    category_name : str
        Exact (case-insensitive) category name.
    year : int
        Fiscal year (e.g. 2011).

    Returns
    -------
    float | None
        The amount in USD, or None if the combination does not exist.
    """
    rows = _query_db(
        """
        SELECT fr.amount
        FROM financial_records fr
             JOIN categories c ON c.id = fr.category_id
        WHERE lower(c.name) = lower(?) AND fr.year = ?
        LIMIT 1;""",
        (category_name, year),
    )
    return rows[0][0] if rows else None


def calculate_percentage(part: float, whole: float, decimals: int = 2) -> float:
    """Return (part / whole) * 100, rounded to the requested number of decimals."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with denominator 0")
    return round((part / whole) * 100, decimals)


# ---------------------------------------------------------------------
# Distractor / supplementary tools (not needed for the answer)
# ---------------------------------------------------------------------

def get_metadata_value(key: str) -> Union[str, None]:
    """Fetch a value from the *metadata* table (pure distraction)."""
    rows = _query_db("SELECT value FROM metadata WHERE key = ?;", (key,))
    return rows[0][0] if rows else None


def list_years() -> List[int]:
    """Return fiscal years present in the database (useful but not strictly required)."""
    rows = _query_db("SELECT year FROM years ORDER BY year;")
    return [r[0] for r in rows]


def get_random_category() -> str:
    """Return a random category name (could be irrelevant)."""
    rows = _query_db("SELECT name FROM categories ORDER BY RANDOM() LIMIT 1;")
    return rows[0][0] if rows else ""
