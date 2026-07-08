import sqlite3
from typing import List, Tuple, Union

"""
Augmented Tool Suite
--------------------
These are the public-facing helpers that an LLM-based agent can employ to
navigate the *augmented* synthetic database produced by
`synthetic_db_generator_augmented.py`.

Unlike the simple tool set (tools.py), the new interface forces the agent to
reason in multiple stages:

1. Discover / obtain the **ID** of a valuation method (e.g., FIFO, LIFO).
2. Discover / obtain the **ID** of an inventory category (e.g., merchandise).
3. Fetch the *net* inventory amount for the chosen combination and fiscal year.
4. Perform arithmetic such as computing percentage changes.

Decoy helper functions are included to increase the search space so that a
weak planner might take spurious routes.
"""

DB_PATH = "synthetic_finance.db"  # default path where the generator writes the DB

# ---------------------------------------------------------------------------
# LOW-LEVEL PRIVATE HELPERS  (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _run_query(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Execute *sql* against the default database and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# PUBLIC TOOLS
# ---------------------------------------------------------------------------

def list_valuation_methods() -> List[str]:
    """Return the names of all valuation methods present in the DB.

    Example:
    >>> list_valuation_methods()
    ['fifo', 'lifo', 'weighted_avg']
    """
    rows = _run_query("SELECT name FROM valuation_methods ORDER BY name;")
    return [r[0] for r in rows]


def get_valuation_method_id(method_name: str) -> int:
    """Translate a valuation method *name* to its internal numeric ID.

    Parameters
    ----------
    method_name : str
        Case-insensitive lookup key (e.g. "FiFo", "lifo").
    """
    rows = _run_query(
        """SELECT id FROM valuation_methods WHERE LOWER(name) = LOWER(?) LIMIT 1;""",
        (method_name,),
    )
    if not rows:
        raise ValueError(f"Unknown valuation method: {method_name}")
    return int(rows[0][0])


def list_inventory_categories() -> List[str]:
    """Return all inventory category names (e.g., merchandise, product_core)."""
    rows = _run_query("SELECT name FROM inventory_categories ORDER BY name;")
    return [r[0] for r in rows]


def get_inventory_category_id(category_name: str) -> int:
    """Translate an inventory *category_name* to its numeric ID."""
    rows = _run_query(
        "SELECT id FROM inventory_categories WHERE LOWER(name) = LOWER(?) LIMIT 1;",
        (category_name,),
    )
    if not rows:
        raise ValueError(f"Unknown inventory category: {category_name}")
    return int(rows[0][0])


def get_net_inventory_amount(year: int, valuation_method_id: int, category_id: int) -> int:
    """Return the *net* inventory amount for the given dimensions.

    The query enforces `is_net = 1` so that agents must be explicit about net vs
    gross figures.
    """
    rows = _run_query(
        """
        SELECT amount
        FROM inventory_values
        WHERE year = ? AND valuation_method_id = ? AND category_id = ? AND is_net = 1
        LIMIT 1;
        """,
        (year, valuation_method_id, category_id),
    )
    if not rows:
        raise ValueError(
            f"No NET inventory found for year={year}, valuation_method_id={valuation_method_id}, category_id={category_id}"
        )
    return int(rows[0][0])

# ---------------------------------------------------------------------------
# Arithmetic utilities (unchanged from the simple tool set)
# ---------------------------------------------------------------------------

def compute_percentage_change(original_value: Union[int, float], new_value: Union[int, float]) -> float:
    """Compute percentage change from *original_value* to *new_value*.

    A positive result indicates an increase; negative indicates a decrease.
    """
    if original_value == 0:
        raise ValueError("Original value is zero; cannot compute percentage change.")
    return (new_value - original_value) / original_value * 100

# ---------------------------------------------------------------------------
# DECOY / DISTRACTOR TOOLS  (increase action space)
# ---------------------------------------------------------------------------

def get_random_inventory_amount(year: int) -> int:
    """Return *some* net inventory amount for the specified year selected at random.

    This tool is intentionally unreliable for the task at hand; it may or may
    not yield the figure an agent really needs.  It exists purely as a
    distractor.
    """
    rows = _run_query(
        """
        SELECT amount
        FROM inventory_values
        WHERE year = ? AND is_net = 1
        ORDER BY RANDOM() LIMIT 1;
        """,
        (year,),
    )
    if not rows:
        raise ValueError(f"No net inventory rows for year {year}")
    return int(rows[0][0])
