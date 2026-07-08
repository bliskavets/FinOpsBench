import sqlite3
from typing import Dict, List, Tuple

DB_PATH = "synthetic_finance.db"  # the path created by synthetic_db_generator_augmented.py


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a read-only SQLite connection to the synthetic database."""
    # URI mode=ro opens the file read-only so the agent cannot mutate data.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Core (useful) tools – an agent must chain several of them to reach the answer
# ---------------------------------------------------------------------------

def get_year_id(calendar_year: int) -> int:
    """Return the surrogate *year_id* that corresponds to the given *calendar_year*.

    Example: get_year_id(2011) -> 4 (actual value depends on the DB contents).
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute("SELECT year_id FROM fiscal_years WHERE calendar_year = ?;", (calendar_year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Calendar year {calendar_year} not found in fiscal_years table.")
        return row[0]


def get_category_id(category_name: str) -> int:
    """Return the *category_id* for the given *category_name*.

    Category names are case-insensitive. Example: "percentage_rent_on_sales".
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(
            "SELECT category_id FROM rental_categories WHERE LOWER(name) = LOWER(?);",
            (category_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Category '{category_name}' not found in rental_categories table.")
        return row[0]


def get_rental_amount_thousands(year_id: int, category_id: int) -> int:
    """Return the rental amount (in *thousands of dollars*) for the given
    (*year_id*, *category_id*) pair.
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT amount_thousands
            FROM rental_amounts
            WHERE year_id = ? AND category_id = ?;
            """,
            (year_id, category_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No rental amount found for year_id={year_id} and category_id={category_id}."
            )
        return row[0]


def convert_thousands_to_dollars(amount_thousands: int) -> int:
    """Convert an amount expressed in *thousands of dollars* to real dollars.

    Example: 8_482 -> 8_482_000.
    """
    return amount_thousands * 1_000


def add_numbers(a: int, b: int) -> int:
    """Return *a + b*.  Provided so the agent must use an explicit arithmetic tool."""
    return a + b


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – NOT needed to answer the question
# ---------------------------------------------------------------------------

def list_all_rental_categories() -> List[str]:
    """Return the list of all rental category names available in the database."""
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute("SELECT name FROM rental_categories ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def list_available_years() -> List[int]:
    """Return all calendar years present in the fiscal_years table."""
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute("SELECT calendar_year FROM fiscal_years ORDER BY calendar_year;")
        return [row[0] for row in cur.fetchall()]


def get_fixed_base_rent_thousands(year: int) -> int:
    """Distraction helper – returns the *fixed_base_rent* amount for *year* (thousands)."""
    yid = get_year_id(year)
    cid = get_category_id("fixed_base_rent")
    return get_rental_amount_thousands(yid, cid)
