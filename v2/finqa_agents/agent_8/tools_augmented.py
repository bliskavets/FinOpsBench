import sqlite3
import os
from typing import List, Tuple

"""
Extended toolset for the *augmented* synthetic database.
All SQL complexity is hidden behind small helper utilities.  Only the helper
function `_run_query` touches the database directly – the rest of the functions
constitute the public tool surface that an external agent can invoke.

The goal is to make the path to the final answer longer than in the basic
version:  an agent has to
  1. discover the numeric identifiers for both a category *and* a year label,
  2. use those two identifiers to retrieve the amount, and finally
  3. perform a financial calculation.

Several extra (distractor) tools are included that are **not** needed for the
solution but look plausibly useful, making the environment trickier.
"""

###############################################################################
# DB location
###############################################################################
_DB_FILE = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")

###############################################################################
# Internal helper (not exposed as a tool)
###############################################################################

def _run_query(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query against the augmented database and return all rows."""
    if not os.path.exists(_DB_FILE):
        raise FileNotFoundError(
            "Augmented database not found. Run synthetic_db_generator_augmented.py first."
        )
    conn = sqlite3.connect(_DB_FILE)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Tool definitions
###############################################################################

def list_payment_categories() -> List[str]:
    """Return the *names* of all payment categories present in the database."""
    rows = _run_query("SELECT name FROM payment_categories ORDER BY name", ())
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Return the internal *category_id* for a given category name.

    Raises:
        ValueError – if the category name does not exist.
    """
    rows = _run_query(
        "SELECT category_id FROM payment_categories WHERE name = ? LIMIT 1",
        (category_name,),
    )
    if not rows:
        raise ValueError(f"Unknown payment category: {category_name}")
    return int(rows[0][0])


def list_year_labels() -> List[str]:
    """Return all distinct textual year labels available (e.g. "2011", "thereafter")."""
    rows = _run_query("SELECT label FROM year_dim ORDER BY label", ())
    return [r[0] for r in rows]


def get_year_id(year_label: str) -> int:
    """Return the internal *year_id* for a given textual year label."""
    rows = _run_query(
        "SELECT year_id FROM year_dim WHERE label = ? LIMIT 1",
        (year_label,),
    )
    if not rows:
        raise ValueError(f"Unknown year label: {year_label}")
    return int(rows[0][0])


def get_amount(category_id: int, year_id: int) -> float:
    """Return the numeric amount for the (category_id, year_id) pair."""
    rows = _run_query(
        """
        SELECT amount FROM payment_amounts
        WHERE category_id = ? AND year_id = ? LIMIT 1
        """,
        (category_id, year_id),
    )
    if not rows:
        raise ValueError(
            f"No amount found for category_id={category_id}, year_id={year_id}"
        )
    return float(rows[0][0])

# Convenience (not required by the official plan but could distract an agent)

def get_average_amount_for_category(category_name: str) -> float:
    """Return the arithmetic mean of all amounts across years for *category_name*."""
    cid = get_category_id(category_name)
    rows = _run_query(
        "SELECT AVG(amount) FROM payment_amounts WHERE category_id = ?",
        (cid,),
    )
    return float(rows[0][0])


def compute_percentage_decrease(former_value: float, later_value: float) -> float:
    """Compute percentage decrease from *former_value* to *later_value*.

    Formula: ((former − later) / former) * 100
    """
    if former_value == 0:
        raise ZeroDivisionError("former_value cannot be zero when computing percentage change.")
    return ((former_value - later_value) / former_value) * 100


def compute_percentage_increase(former_value: float, later_value: float) -> float:
    """Compute percentage increase (inverse of decrease) – *distractor tool*."""
    if former_value == 0:
        raise ZeroDivisionError("former_value cannot be zero when computing percentage change.")
    return ((later_value - former_value) / former_value) * 100


def format_percentage(value: float, decimals: int = 2) -> str:
    """Format *value* as a percentage string with the specified number of decimals."""
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(value)

###############################################################################
# Public export list – only callable names appear here
###############################################################################

__all__ = [
    "list_payment_categories",
    "get_category_id",
    "list_year_labels",
    "get_year_id",
    "get_amount",
    "get_average_amount_for_category",
    "compute_percentage_decrease",
    "compute_percentage_increase",  # distractor
    "format_percentage",
]