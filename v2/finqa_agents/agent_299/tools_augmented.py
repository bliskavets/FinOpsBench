import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import List, Optional

"""
Augmented toolset for the finance synthetic environment.
All tools are thin wrappers that expose specific, human-readable operations
on top of the underlying SQLite database produced by
`synthetic_db_generator_augmented.py`.

The tools are intentionally granular so that answering the target question
requires several successive calls (multi-hop reasoning).  A handful of extra
"distractor" tools are also included – they surface information that is not
needed for the final answer but looks plausibly relevant.
"""

DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers (NOT exposed as tools)                                     #
###############################################################################

def _conn_ro():
    """Return a read-only SQLite connection to prevent tampering by the agent."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

###############################################################################
# Core tools (useful for solving the task)                                    #
###############################################################################

def list_maturity_labels() -> List[str]:
    """Return every `year_label` stored in the `maturities_schedule` table."""
    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year_label FROM maturities_schedule ORDER BY year_label;")
        return [row[0] for row in cur.fetchall()]


def get_maturity_amount(label: str) -> Optional[int]:
    """Return the amount (thousands USD) for a given maturity `label` (case-insensitive)."""
    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM maturities_schedule WHERE lower(year_label)=lower(?) LIMIT 1;",
            (label, ),
        )
        row = cur.fetchone()
        return row[0] if row else None


def list_debt_categories() -> List[str]:
    """Return all debt category names available in the database."""
    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute("SELECT category_name FROM debt_category ORDER BY category_name;")
        return [row[0] for row in cur.fetchall()]


def list_metrics_for_category(category_name: str) -> List[str]:
    """List every metric stored for a given debt category (e.g., 'total', 'face_value')."""
    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT metric FROM debt_amounts
            WHERE debt_category_id = (
                SELECT id FROM debt_category WHERE lower(category_name)=lower(?)
            )
            ORDER BY metric;
            """,
            (category_name,),
        )
        return [row[0] for row in cur.fetchall()]


def get_debt_amount(category_name: str, metric: str = "total") -> Optional[int]:
    """Fetch the amount (thousands USD) for `metric` of the chosen debt category."""
    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount FROM debt_amounts
            WHERE metric = ? AND debt_category_id = (
                SELECT id FROM debt_category WHERE lower(category_name)=lower(?)
            )
            LIMIT 1;
            """,
            (metric, category_name),
        )
        row = cur.fetchone()
        return row[0] if row else None


def compute_percentage(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Utility to compute (numerator / denominator) * 100 rounded to `decimals`."""
    if denominator == 0:
        raise ValueError("Denominator cannot be zero for percentage calculations.")

    quantize_mask = "0." + ("0" * (decimals - 1)) + "1" if decimals > 0 else "0"
    pct = (Decimal(numerator) / Decimal(denominator) * Decimal("100")).quantize(
        Decimal(quantize_mask), rounding=ROUND_HALF_UP
    )
    return f"{pct}%"

###############################################################################
# Distractor / potentially misleading tools                                   #
###############################################################################

def list_adjustments() -> List[str]:
    """Return all adjustment names stored in the `adjustments` table."""
    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM adjustments ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_adjustment_amount(name: str) -> Optional[int]:
    """Get the numerical amount of a specific adjustment (possibly negative)."""
    with _conn_ro() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM adjustments WHERE lower(name)=lower(?) LIMIT 1;",
            (name,),
        )
        row = cur.fetchone()
        return row[0] if row else None

###############################################################################
# __all__ declaration to restrict implicit imports                            #
###############################################################################

__all__ = [
    # Core tools
    "list_maturity_labels",
    "get_maturity_amount",
    "list_debt_categories",
    "list_metrics_for_category",
    "get_debt_amount",
    "compute_percentage",
    # Distractors
    "list_adjustments",
    "get_adjustment_amount",
]