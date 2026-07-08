import sqlite3
from typing import List, Tuple, Optional

# Path to the database produced by synthetic_db_generator_augmented.py
DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Low-level helpers (internal)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a *read-only* connection to the sqlite database."""
    # `check_same_thread=False` because some agents might use threads.
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def _fetchone(query: str, params: Tuple) -> Optional[Tuple]:
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(query, params)
        return cur.fetchone()


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def search_items_by_keyword(keyword: str) -> List[Tuple[int, str]]:
    """Search the *items* catalog for entries that contain the supplied keyword.

    Parameters
    ----------
    keyword : str
        Case-insensitive keyword or phrase.

    Returns
    -------
    List[Tuple[int, str]]
        A list of tuples (item_id, item_name) matching the keyword, possibly empty.
    """
    like_pattern = f"%{keyword.lower()}%"
    rows = _fetchall(
        """
        SELECT item_id, item_name FROM items
        WHERE LOWER(item_name) LIKE ?
        ORDER BY item_name
        """,
        (like_pattern,),
    )
    return rows


def get_item_id(item_name: str) -> Optional[int]:
    """Resolve *exact* item name to its identifier.
    Returns None if not found."""
    row = _fetchone("SELECT item_id FROM items WHERE item_name = ?;", (item_name,))
    return None if row is None else int(row[0])


def get_year_id(year: int) -> Optional[int]:
    """Map a calendar year (e.g., 2012) to the internal year_id."""
    row = _fetchone("SELECT year_id FROM fiscal_years WHERE year = ?;", (year,))
    return None if row is None else int(row[0])


def get_metric_value(item_id: int, year_id: int) -> Optional[float]:
    """Retrieve the numeric *value* for a given (item_id, year_id) pair."""
    row = _fetchone(
        """
        SELECT value FROM metrics
        WHERE item_id = ? AND year_id = ?
        LIMIT 1;
        """,
        (item_id, year_id),
    )
    return None if row is None else float(row[0])


def compute_percentage_change(old_value: float, new_value: float) -> float:
    """Compute ((new − old) / old) × 100.

    Raises
    ------
    ValueError
        If *old_value* is zero.
    """
    if old_value == 0:
        raise ValueError("old_value must be non-zero to compute percentage change")
    return ((new_value - old_value) / old_value) * 100.0

# ---------------------------------------------------------------------------
# Distraction / supporting tools (not required for the correct answer)
# ---------------------------------------------------------------------------

def list_business_units() -> List[str]:
    """Return all business unit names available in the database."""
    rows = _fetchall("SELECT unit_name FROM business_unit ORDER BY unit_name;")
    return [r[0] for r in rows]


def get_unit_metric(unit_name: str, item_keyword: str, year: int) -> Optional[float]:
    """Fetch a metric for a specific *business unit* after fuzzy matching an item.

    This function exists mostly as noise; it is **not** needed to
    answer the primary question.
    """
    # Resolve unit
    row = _fetchone("SELECT unit_id FROM business_unit WHERE unit_name = ?;", (unit_name,))
    if row is None:
        return None
    unit_id = int(row[0])

    # Resolve item (first match by keyword)
    items = search_items_by_keyword(item_keyword)
    if not items:
        return None
    item_id = items[0][0]

    # Resolve year
    year_id = get_year_id(year)
    if year_id is None:
        return None

    return get_metric_value(item_id, year_id)
