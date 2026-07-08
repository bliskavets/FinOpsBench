"""tools_augmented.py
Extended set of callable helper-functions ("tools") for the augmented
synthetic finance database produced by *synthetic_db_generator_augmented.py*.
The goal of this collection is to enable the agent to recover the answer to
our task – what percentage of total inventories was raw materials &
packaging in 2007 – but only through a multi-step reasoning chain.

Guiding ideas for the tool design
---------------------------------
1.  The *headline* figure for the category of interest (raw materials &
    packaging) **exists** in the database, but *no* single tool returns it
    outright.  Instead, agents must pull the *breakdown* of that category and
    manually aggregate it (two hops).
2.  A convenience tool returns the *total* inventories amount, because that
    figure is not decomposed further in the DB (without adding excessive
    complexity).
3.  Classic utility helpers (percentage math and formatting) are still
    provided because they are domain-agnostic, but we do *not* surface any
    low-level SQL access – everything remains nicely abstracted.
4.  Several distractor helpers expose unrelated or only tangentially relevant
    data.  Well-behaved agents should be able to ignore them, but their
    presence increases the search space and, therefore, task difficulty.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

###############################################################################
# Internal helpers (not exported)
###############################################################################

_DB_FILENAME = "synthetic_finance.db"


def _get_connection(db_path: Path | None = None) -> sqlite3.Connection:  # noqa: D401
    """Return a *read-only* SQLite connection to the augmented DB."""
    if db_path is None:
        db_path = Path(__file__).with_name(_DB_FILENAME)
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file '{db_path}' was not found. Please run the "
            "augmented generator first."
        )
    return sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)


def _get_category_id(code: str) -> int:
    """Translate a *category code* (e.g. "raw_materials_and_packaging") to the
    corresponding surrogate ID in *inventory_categories*.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT id FROM inventory_categories WHERE code = ?;", (code,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown inventory category code: '{code}'.")
        (cat_id,) = row
        return int(cat_id)


###############################################################################
# Public tools
###############################################################################

__all__: List[str] = [
    # Discovery helpers
    "list_inventory_categories",
    # Core retrieval helpers (multi-hop path to ground truth)
    "get_category_breakdown",
    "sum_amounts",
    "get_total_inventory",
    # Generic utilities
    "calculate_percentage",
    "format_percentage",
    # Distractors (exported on purpose)
    "get_obsolete_inventory_amount",
    "get_random_years_with_data",
]

# -------------------------------------------------------------------------
# Discovery helpers
# -------------------------------------------------------------------------

def list_inventory_categories() -> List[str]:
    """Return a list of *category codes* that exist in the database.

    Example output: ["raw_materials_and_packaging", "finished_goods", ...]
    """
    with _get_connection() as conn:
        cur = conn.execute("SELECT code FROM inventory_categories ORDER BY code;")
        return [row[0] for row in cur.fetchall()]


# -------------------------------------------------------------------------
# Core retrieval helpers – **crucial** for solving the task
# -------------------------------------------------------------------------

def get_category_breakdown(year: int, category_code: str) -> List[Tuple[str, float]]:
    """Return a list of (sub_category, amount) tuples for *year*/*category_code*.

    The sum of the *amount* column represents the full amount for that
    category in the given year (subject to floating-point noise).  If no
    breakdown exists, an empty list is returned.
    """
    cat_id = _get_category_id(category_code)
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT sub_category, amount
            FROM inventory_breakdown
            WHERE year = ? AND parent_category_id = ?
            ORDER BY sub_category;
            """,
            (year, cat_id),
        )
        return [(sub, float(val)) for sub, val in cur.fetchall()]


def sum_amounts(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers."""
    return float(sum(values))


def get_total_inventory(year: int) -> float:
    """Return the *total* inventories value for *year* (in millions USD)."""
    total_id = _get_category_id("total")
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT amount FROM inventory_amounts WHERE year = ? AND category_id = ?;",
            (year, total_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No total inventory data for year={year}.")
        return float(row[0])


# -------------------------------------------------------------------------
# Generic utilities (math / formatting)
# -------------------------------------------------------------------------

def calculate_percentage(numerator: float, denominator: float) -> float:
    """Compute *numerator / denominator * 100*. Raises on zero denominator."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero.")
    return (numerator / denominator) * 100.0


def format_percentage(value: float, *, rounding: str = "nearest_int") -> str:
    """Human-friendly formatting of a raw percentage value.

    rounding="nearest_int"   –> "49%"
    rounding="one_decimal"   –> "49.1%"
    """
    if rounding == "nearest_int":
        return f"{round(value)}%"
    elif rounding == "one_decimal":
        return f"{round(value, 1):.1f}%"
    else:
        raise ValueError(f"Unsupported rounding mode '{rounding}'.")


# -------------------------------------------------------------------------
# Distractor helpers (exported but NOT needed for the correct plan)
# -------------------------------------------------------------------------

def get_obsolete_inventory_amount(year: int) -> float:
    """Return the amount of *obsolete inventory* for the specified year.
    This figure is irrelevant to the primary task but may tempt the agent.
    """
    cat_id = _get_category_id("obsolete_inventory")
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT amount FROM inventory_amounts WHERE year = ? AND category_id = ?;",
            (year, cat_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No obsolete inventory data for year={year}.")
        return float(row[0])


def get_random_years_with_data(limit: int = 3) -> List[int]:
    """Return *limit* random fiscal years for which inventory data exists.
    Purely a distraction – does not help solve the question.
    """
    with _get_connection() as conn:
        cur = conn.execute("SELECT DISTINCT year FROM inventory_amounts ORDER BY RANDOM() LIMIT ?;", (limit,))
        return [int(r[0]) for r in cur.fetchall()]