import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

"""
Augmented tools for the synthetic corporate-finance environment
================================================================
The helper functions below provide a **read-only** abstraction layer around
`synthetic_finance.db`, which was produced by *synthetic_db_generator_ 
augmented.py*.

The core information still lives in two tables (`expense_items`,
`corporate_expense_values`) but additional tables were introduced purely to
increase noise.  None of these tools exposes raw SQL or table names to the
calling agent––each helper presents a semantically meaningful capability that
could plausibly exist in a real analytics code-base.

Design goals
------------
1.  Keep the answer reachable only after TWO OR MORE tool invocations.
2.  Provide "distractor" tools that look useful but are irrelevant for the
    target question so that an incautious agent may follow a wrong path.
3.  Maintain *read-only* access to the database via a centralised private
    connection helper.
"""

DB_FILE = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper – never exposed as a public tool
# ---------------------------------------------------------------------------

def _get_ro_connection() -> sqlite3.Connection:
    """Return a *read-only* connection object to the SQLite DB.

    The URI parameter `mode=ro` guarantees that no write operations can be
    performed via this handle.
    """
    if not DB_FILE.exists():
        raise FileNotFoundError(
            f"The database {DB_FILE} does not exist. Did you run the augmented "
            "DB generator first?"
        )

    return sqlite3.connect(f"file:{DB_FILE}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# High-level semantic tools
# ---------------------------------------------------------------------------


def list_all_categories() -> List[str]:
    """Return **all** distinct expense categories available in the DB.

    A *category* is just a label that groups related expense items together.
    Knowing the list of categories can be the first step before drilling down
    into a specific group.
    """
    with _get_ro_connection() as conn:
        rows = conn.execute("SELECT DISTINCT category FROM expense_items ORDER BY category;").fetchall()
    return [row[0] for row in rows if row[0] is not None]



def get_items_in_category(category: str) -> List[str]:
    """Return the names of all expense items that belong to *category*.

    Parameters
    ----------
    category : str
        Case-insensitive category name (e.g. ``"pensions & benefits"``).
    """
    with _get_ro_connection() as conn:
        rows = conn.execute(
            """
            SELECT name
            FROM expense_items
            WHERE LOWER(category) = LOWER(?)
            ORDER BY name COLLATE NOCASE;
            """,
            (category,),
        ).fetchall()
    return [row[0] for row in rows]



def search_expense_items(keyword: str) -> List[str]:
    """Return a list of **item names** whose *name* contains *keyword*.

    Useful when the caller only vaguely knows the wording of the line item.
    Search is case-insensitive and matches any substring.
    """
    like_pattern = f"%{keyword.lower()}%"
    with _get_ro_connection() as conn:
        rows = conn.execute(
            """
            SELECT name
            FROM expense_items
            WHERE LOWER(name) LIKE ?
            ORDER BY name COLLATE NOCASE;
            """,
            (like_pattern,),
        ).fetchall()
    return [row[0] for row in rows]



def get_expense_value(item_name: str, year: int) -> float:
    """Return the **numeric value** (in millions USD) for *item_name* in *year*.

    The exact sign stored in the database is preserved.  The function raises
    ``ValueError`` if the combination does not exist.
    """
    with _get_ro_connection() as conn:
        row = conn.execute(
            """
            SELECT cev.value
            FROM expense_items ei
            JOIN corporate_expense_values cev USING (item_id)
            WHERE LOWER(ei.name) = LOWER(?) AND cev.fiscal_year = ?;
            """,
            (item_name, year),
        ).fetchone()
    if row is None:
        raise ValueError(f"No record found for item '{item_name}' in {year}.")
    return float(row[0])


# ---------------------------------------------------------------------------
# Convenience / composite tools (may shorten—but still require prior calls)
# ---------------------------------------------------------------------------


def compute_ratio_between_items(
    numerator_item: str, denominator_item: str, year: int, absolute_denominator: bool = True
) -> float:
    """Return *numerator_item / denominator_item* for the specified *year*.

    By default the denominator's absolute value is used because many corporate
    financial lines are recorded as negatives (e.g. expenses, losses).
    """
    num = get_expense_value(numerator_item, year)
    den = get_expense_value(denominator_item, year)
    if absolute_denominator:
        den = abs(den)
    if den == 0:
        raise ZeroDivisionError("Denominator evaluates to zero; ratio undefined.")
    return num / den


# ---------------------------------------------------------------------------
# Irrelevant / distraction tools
# ---------------------------------------------------------------------------


def get_cash_flow_value(line_item: str, year: int) -> Optional[float]:
    """Return the cash-flow figure for *line_item* in *year*.

    This helper is **not** needed for the target question but is provided to
    emulate a realistic analytics surface (and potentially mislead an agent)."""
    with _get_ro_connection() as conn:
        row = conn.execute(
            "SELECT value FROM cash_flow WHERE LOWER(line_item) = LOWER(?) AND fiscal_year = ?;",
            (line_item, year),
        ).fetchone()
    return None if row is None else float(row[0])


__all__ = [
    "list_all_categories",
    "get_items_in_category",
    "search_expense_items",
    "get_expense_value",
    "compute_ratio_between_items",
    "get_cash_flow_value",  # noise
]
