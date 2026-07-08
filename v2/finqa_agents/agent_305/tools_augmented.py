import sqlite3
from typing import List, Tuple, Optional

# -------------------------------------------------------------
# Location of the (augmented) synthetic database file
# -------------------------------------------------------------
DATABASE_FILE = "synthetic_finance.db"


# -------------------------------------------------------------
# Internal helper – open the SQLite DB in read-only mode
# -------------------------------------------------------------

def _connect(db_path: str = DATABASE_FILE) -> sqlite3.Connection:
    """Return a *read-only* connection to the augmented synthetic DB."""
    # immutable=1 enforces read-only access.  The URI syntax is required.
    return sqlite3.connect(f"file:{db_path}?mode=ro&immutable=1", uri=True)


# -------------------------------------------------------------
# Utility helpers (generic)
# -------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = _connect()
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    conn = _connect()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


# -------------------------------------------------------------
# TOOLS EXPOSED TO THE AGENT (augmented set)
# -------------------------------------------------------------

def list_categories() -> List[str]:
    """Return all available balance-sheet categories (e.g. liquidity, debt …)."""
    rows = _fetchall("SELECT category FROM categories ORDER BY category;")
    return [r[0] for r in rows]


def get_primary_liquidity_category() -> str:
    """Return the canonical category name that groups cash and cash-equivalent items.

    The current schema uses the literal string "liquidity" for that purpose but we
    purposefully fetch it from the DB instead of hard-coding, so that an agent must
    call this function (one hop) before it can enumerate its items (another hop).
    """
    row = _fetchone(
        """
        SELECT category
        FROM categories
        WHERE lower(category) LIKE '%liquid%'
        LIMIT 1;
        """
    )
    if row is None:
        raise RuntimeError("Could not locate the liquidity category in the database.")
    return row[0]


def list_items_for_category(category: str) -> List[str]:
    """Return item names that belong to the given *category*."""
    rows = _fetchall(
        """
        SELECT name FROM items WHERE category = ? ORDER BY name;
        """,
        (category,),
    )
    return [r[0] for r in rows]


def get_years_with_data(item_name: str) -> List[int]:
    """Given an *item_name*, list years for which numeric values are stored."""
    rows = _fetchall(
        """
        SELECT DISTINCT year
        FROM balance_sheet_values AS v
        JOIN items i ON i.id = v.item_id
        WHERE i.name = ?
        ORDER BY year;
        """,
        (item_name,),
    )
    return [r[0] for r in rows]


def get_amount_for_item_year(item_name: str, year: int) -> float:
    """Return the *amount* (in millions USD) recorded for *item_name* in *year*."""
    row = _fetchone(
        """
        SELECT v.amount
        FROM balance_sheet_values AS v
        JOIN items i ON i.id = v.item_id
        WHERE i.name = ? AND v.year = ?;
        """,
        (item_name, year),
    )
    if row is None:
        raise ValueError(f"No value found for item '{item_name}' in {year}.")
    return row[0]


def compute_percentage(current: float, previous: float) -> str:
    """Return what *current* represents of *previous* as a percentage (one decimal place)."""
    if previous == 0:
        raise ZeroDivisionError("Previous value is zero – cannot compute percentage.")
    pct = round((current / previous) * 100, 1)
    return f"{pct}%"

# --------------------------------------------------------------------------
# Distractor tools (useful for red-herrings but *not* for the correct plan)
# --------------------------------------------------------------------------

def list_debt_items() -> List[str]:
    """Return the names of all balance-sheet items categorised as debt."""
    return list_items_for_category("debt")


def get_company_policy_titles(revision_year: int) -> List[str]:
    """Return titles of company policies that were revised in *revision_year*.

    This is an intentionally irrelevant helper.  It never needs to be invoked to
    solve the liquidity question but exists to increase the search space.
    """
    rows = _fetchall(
        "SELECT title FROM company_policies WHERE revision_year = ?;", (revision_year,)
    )
    return [r[0] for r in rows]
