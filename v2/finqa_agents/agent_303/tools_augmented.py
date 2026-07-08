import sqlite3
from typing import List, Tuple, Optional

"""tools_augmented.py
~~~~~~~~~~~~~~~~~~~~~
Utility layer that exposes high-level, human-readable helper functions ("tools")
on top of the **augmented** synthetic database produced by
*synthetic_db_generator_augmented.py*.

The agent will receive *only* these functions (together with their docstrings)
– direct SQL queries are not possible.  All functions are intentionally small
and single-purpose so that multi-step tool-calling chains are required to solve
non-trivial tasks.
"""

###############################################################################
# Internal helpers – *not* exposed to the agent directly
###############################################################################
_DB_PATH = "synthetic_finance.db"


def _get_conn(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a sqlite3 connection to the synthetic finance DB."""
    return sqlite3.connect(db_path or _DB_PATH)


###############################################################################
# Tool 1: Category exploration helpers
###############################################################################

def list_all_collateral_categories(db_path: Optional[str] = None) -> List[str]:
    """Return a list of every collateral category available in the database.

    This can be useful for discovering which *name* must be supplied to
    follow-up retrieval functions.  The function returns the **text names** in
    arbitrary order.
    """
    conn = _get_conn(db_path)
    try:
        cur = conn.execute("SELECT name FROM collateral_categories")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_primary_collateral_category(db_path: Optional[str] = None) -> str:
    """Return the *name* of the category that is marked as the primary target.

    The schema labels the one category that is pertinent for the task with
    *is_primary_target = 1*.  This helper surfaces its *name* so that an agent
    does not need to inspect raw flags via SQL.
    """
    conn = _get_conn(db_path)
    try:
        cur = conn.execute(
            "SELECT name FROM collateral_categories WHERE is_primary_target = 1"
        )
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("Primary collateral category not found – DB corrupt?")
        return row[0]
    finally:
        conn.close()

###############################################################################
# Tool 2: Record-level access helpers
###############################################################################

def fetch_collateral_record(
    category_name: str, year: int, db_path: Optional[str] = None
) -> Tuple[float, str]:
    """Return the *amount* and *unit* for a given category/year combination.

    Parameters
    ----------
    category_name : str
        Exact textual name as stored in ``collateral_categories.name``.
    year : int
        Calendar year (e.g., 2008, 2009).

    Returns
    -------
    (amount, unit) : Tuple[float, str]
        *amount* is the numerical value; *unit* is either ``"billion"`` or
        ``"million"``.
    """
    conn = _get_conn(db_path)
    try:
        cur = conn.execute(
            """
            SELECT cv.amount, cv.unit
            FROM collateral_values AS cv
            JOIN collateral_categories AS cc ON cc.category_id = cv.category_id
            JOIN years               AS y  ON y.year_id       = cv.year_id
            WHERE cc.name = ? AND y.year = ?
            """,
            (category_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No collateral record found for category '{category_name}' in year {year}."
            )
        return float(row[0]), row[1]
    finally:
        conn.close()

###############################################################################
# Tool 3: Unit conversion helper
###############################################################################

def convert_to_billions(amount: float, unit: str) -> float:
    """Convert *amount* denominated in ``unit`` to an equivalent value in *billions*.

    The database stores figures in either ``"million"`` or ``"billion"``.
    Conversions follow the simple relation: 1 billion = 1 000 million.
    """
    unit = unit.lower().strip()
    if unit == "billion":
        return amount
    if unit == "million":
        return amount / 1_000.0
    raise ValueError(f"Unknown unit '{unit}'.")

###############################################################################
# Tool 4: Math helper
###############################################################################

def calculate_percent_change(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Example: ``calculate_percent_change(110, 100) -> 10.0``
    The result is **rounded to one decimal place**.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percent change.")
    return round((new_value - old_value) / old_value * 100.0, 1)

###############################################################################
# *Distractor* Tool – not useful for the target question but available.
###############################################################################

def get_random_financial_fact() -> str:
    """Return a random (irrelevant) financial fun fact.

    This tool exists solely to add noise to the tool landscape.
    """
    import random

    facts = [
        "The first paper money was created in China 1,400 years ago.",
        "The NYSE was founded in 1792 under a buttonwood tree on Wall Street.",
        "Credit cards were first used in the 1920s.",
        "The word 'salary' comes from the Latin word 'salarium', referring to money paid to soldiers for salt.",
    ]
    return random.choice(facts)
