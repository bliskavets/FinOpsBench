import sqlite3
from typing import List, Tuple, Optional

"""
Augmented Tooling Layer
-----------------------
These tools provide controlled (and somewhat fragmented) access to the
underlying augmented synthetic_finance.db database.  They are the ONLY way a
language-model agent is expected to gather numeric evidence for the task.

A deliberate design goal is to require multi-step reasoning:
1. Discover the exact canonical category names using a fuzzy lookup helper.
2. Fetch the annual financing amounts for those discovered categories.
3. Perform the arithmetic (ratio) locally – no single tool gives the final
   answer in one hop.

A handful of extra, not-strictly-necessary helpers are included to
potentially distract or mislead an inattentive agent (e.g., quarterly values
or macro indicators).  The correct solution path, however, only needs the
first three groups of tools listed below.

Main useful tools
=================
• find_categories_containing(keyword)
• get_financing_amount(year, category_name)
• compute_ratio(numerator, denominator, decimal_places=1)

Supplementary / distractor tools
================================
• list_all_categories()
• list_categories_for_year(year)
• get_category_grouping(category_name)
• get_quarterly_financing_amount(year, quarter, category_name)
• get_macro_indicator(year, indicator_name)
"""

_DEFAULT_DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT EXPOSED as tools)                                     #
###############################################################################

def _fetch_one(query: str, params: Tuple, db_path: str = _DEFAULT_DB_PATH) -> Optional[Tuple]:
    """Run a SELECT expected to yield exactly one row (or None)."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple, db_path: str = _DEFAULT_DB_PATH) -> List[Tuple]:
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public tools                                                                #
###############################################################################

def list_all_categories() -> List[str]:
    """Return **all** financing category names stored in the database."""
    rows = _fetch_all("SELECT name FROM categories ORDER BY name", tuple())
    return [r[0] for r in rows]


def find_categories_containing(keyword: str) -> List[str]:
    """Fuzzy lookup: return category names whose *name* contains *keyword* (case-insensitive)."""
    pattern = f"%{keyword.lower()}%"
    rows = _fetch_all(
        """
        SELECT name FROM categories
        WHERE LOWER(name) LIKE ?
        ORDER BY name
        """,
        (pattern,),
    )
    return [r[0] for r in rows]


def list_categories_for_year(year: int) -> List[str]:
    """Return category names that have *yearly* financing records for the specified calendar *year*."""
    rows = _fetch_all(
        """
        SELECT DISTINCT c.name
        FROM financing_records fr
        JOIN years y  ON y.year_id = fr.year_id
        JOIN categories c ON c.category_id = fr.category_id
        WHERE y.calendar_year = ?
        ORDER BY c.name
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_category_grouping(category_name: str) -> str:
    """Return the higher-level *grouping* (e.g., 'collateralized_financing') for a category."""
    row = _fetch_one(
        "SELECT grouping FROM categories WHERE name = ?",
        (category_name,),
    )
    if row is None:
        raise ValueError(f"Unknown category '{category_name}'.")
    return row[0]


def _lookup_ids(year: int, category_name: str) -> Tuple[int, int]:
    """Translate human-readable inputs into surrogate keys used by the fact table."""
    year_row = _fetch_one("SELECT year_id FROM years WHERE calendar_year = ?", (year,))
    cat_row = _fetch_one("SELECT category_id FROM categories WHERE name = ?", (category_name,))
    if year_row is None:
        raise ValueError(f"No such year {year} in database.")
    if cat_row is None:
        raise ValueError(f"Unknown category '{category_name}'.")
    return year_row[0], cat_row[0]


def get_financing_amount(year: int, category_name: str) -> float:
    """Return the *annual* financing amount (in millions) for *category_name* in *year*."""
    year_id, cat_id = _lookup_ids(year, category_name)
    row = _fetch_one(
        """
        SELECT amount_millions
        FROM financing_records
        WHERE year_id = ? AND category_id = ?
        """,
        (year_id, cat_id),
    )
    if row is None:
        raise ValueError(
            f"No financing record for category '{category_name}' in year {year}.")
    return float(row[0])


def get_quarterly_financing_amount(year: int, quarter: str, category_name: str) -> float:
    """(Distractor) Return the *quarterly* financing amount for the given inputs."""
    if quarter not in {"Q1", "Q2", "Q3", "Q4"}:
        raise ValueError("quarter must be one of 'Q1' … 'Q4'")
    year_id, cat_id = _lookup_ids(year, category_name)
    row = _fetch_one(
        """
        SELECT amount_millions
        FROM quarterly_financing_records
        WHERE year_id = ? AND quarter = ? AND category_id = ?
        """,
        (year_id, quarter, cat_id),
    )
    if row is None:
        raise ValueError("No quarterly record found for the supplied inputs.")
    return float(row[0])


def get_macro_indicator(year: int, indicator_name: str) -> float:
    """(Distractor) Fetch a macro-economic indicator value for *year*."""
    row = _fetch_one(
        """
        SELECT indicator_value
        FROM macro_indicators
        WHERE calendar_year = ? AND indicator_name = ?
        """,
        (year, indicator_name),
    )
    if row is None:
        raise ValueError("Requested macro indicator not found.")
    return float(row[0])


def compute_ratio(numerator: float, denominator: float, decimal_places: int = 1) -> float:
    """Compute *numerator / denominator* rounded to *decimal_places* decimal places."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; cannot compute ratio.")
    return round(numerator / denominator, decimal_places)
