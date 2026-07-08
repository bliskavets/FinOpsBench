import sqlite3
from typing import List, Optional, Tuple

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _connect():
    """Get a **read-only** connection to the augmented synthetic database."""
    # `uri=True` with immutable=1 opens DB read-only (safer for tool users)
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Public tool functions (these will be exposed to the agent)
# ---------------------------------------------------------------------------


def list_all_categories() -> List[str]:
    """Return all high-level financial statement categories available.

    Example output: ["Intangible Assets", "Liabilities", "Revenues", ...]
    """
    con = _connect()
    cur = con.cursor()
    cur.execute("SELECT category_name FROM item_categories ORDER BY category_name;")
    cats = [r[0] for r in cur.fetchall()]
    con.close()
    return cats


def list_items_in_category(category_name: str) -> List[str]:
    """Return every item that belongs to the supplied *category_name*."""
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT i.name
        FROM items i
        JOIN item_categories c ON c.id = i.category_id
        WHERE c.category_name = ?
        ORDER BY i.name;
        """,
        (category_name,),
    )
    items = [r[0] for r in cur.fetchall()]
    con.close()
    return items


def search_items_by_keyword(keyword: str) -> List[str]:
    """Search *items* table (case-insensitive) for names that contain *keyword*."""
    kw = f"%{keyword.lower()}%"
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT name
        FROM items
        WHERE lower(name) LIKE ?
        ORDER BY name;
        """,
        (kw,),
    )
    hits = [r[0] for r in cur.fetchall()]
    con.close()
    return hits


def get_years_for_item(item_name: str) -> List[int]:
    """Return every fiscal year for which *item_name* has a recorded amount."""
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT DISTINCT fiscal_year
        FROM financial_amounts fa
        JOIN items i ON i.id = fa.item_id
        WHERE i.name = ?
        ORDER BY fiscal_year;
        """,
        (item_name,),
    )
    years = [r[0] for r in cur.fetchall()]
    con.close()
    return years


def get_amount_for_item_year(item_name: str, year: int) -> Optional[int]:
    """Return the *amount_thousands* associated with (*item_name*, *year*)."""
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT amount_thousands
        FROM financial_amounts fa
        JOIN items i ON i.id = fa.item_id
        WHERE i.name = ? AND fa.fiscal_year = ?;
        """,
        (item_name, year),
    )
    row = cur.fetchone()
    con.close()
    return None if row is None else row[0]


def get_amounts_for_item_between_years(
    item_name: str, start_year: int, end_year: int
) -> List[Tuple[int, int]]:
    """Return a list of (year, amount_thousands) for *item_name* in the inclusive
    range *start_year*-*end_year*.
    """
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT fiscal_year, amount_thousands
        FROM financial_amounts fa
        JOIN items i ON i.id = fa.item_id
        WHERE i.name = ? AND fiscal_year BETWEEN ? AND ?
        ORDER BY fiscal_year;
        """,
        (item_name, start_year, end_year),
    )
    results = [(row[0], row[1]) for row in cur.fetchall()]
    con.close()
    return results


def convert_thousands_to_units(amount_thousands: int) -> int:
    """Helper to convert a value expressed *in thousands* to regular units."""
    return amount_thousands * 1000
