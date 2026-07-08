import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import List, Dict, Tuple

"""
A richer (and slightly more confusing) collection of tools that sit on top of the
augmented synthetic finance database.  Only a subset of the helpers are actually
required to compute the final answer, but several distractors are intentionally
included to make the environment harder for autonomous agents.
"""

# ---------------------------------------------------------------------------
# Low-level DB handling (shared / cached connection)
# ---------------------------------------------------------------------------
DB_PATH = Path("synthetic_finance.db")


@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a cached sqlite3 connection to the augmented synthetic DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic finance DB expected at {DB_PATH.resolve()} – did you run the generator?"
        )
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # named access for columns
    return conn


# ---------------------------------------------------------------------------
#                Obligation-centric tools (relevant to the task)
# ---------------------------------------------------------------------------

def list_all_obligation_categories() -> List[str]:
    """Return *all* obligation category names that appear in the database (including distractors)."""
    cur = _get_connection().execute("SELECT name FROM categories ORDER BY name")
    return [row["name"] for row in cur.fetchall()]


def get_category_id(category_name: str) -> int:
    """Return the internal category id that corresponds to the provided name (case-insensitive)."""
    cur = _get_connection().execute(
        "SELECT id FROM categories WHERE lower(name) = lower(?)", (category_name,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category '{category_name}' not found in the database.")
    return row["id"]


def get_total_for_category_id(category_id: int) -> float:
    """Given a *category id*, fetch the total contractual obligation amount (in millions)."""
    cur = _get_connection().execute(
        "SELECT total_amount FROM obligations_summary WHERE category_id = ?",
        (category_id,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No obligation summary found for category id {category_id}. Perhaps it's a pure distractor?"
        )
    return float(row["total_amount"])


def get_payment_buckets(category_name: str) -> Dict[str, float]:
    """Return the granular payment schedule for a given category as a {bucket: amount} mapping."""
    cat_id = get_category_id(category_name)
    cur = _get_connection().execute(
        """
        SELECT period_bucket, amount
        FROM obligation_payments
        WHERE obligation_id = (SELECT id FROM obligations_summary WHERE category_id = ?)
        """,
        (cat_id,),
    )
    return {row["period_bucket"]: float(row["amount"]) for row in cur.fetchall()}


def get_contractual_obligations_total() -> float:
    """Return the aggregate contractual obligations total disclosed by the company (in millions)."""
    cur = _get_connection().execute(
        "SELECT amount FROM totals WHERE id = 1 AND description = 'contractual obligations total'"
    )
    row = cur.fetchone()
    if row is not None:
        return float(row["amount"])

    # Fallback: sum the *relevant* obligations (exclude distractors)
    cur = _get_connection().execute(
        "SELECT SUM(total_amount) AS aggregate FROM obligations_summary os "
        "JOIN categories c ON c.id = os.category_id "
        "WHERE c.name NOT IN ('software subscriptions', 'maintenance contracts', 'data-center hosting')"
    )
    return float(cur.fetchone()["aggregate"])


# ---------------------------------------------------------------------------
#                Distractor / supplemental financial-data tools
# ---------------------------------------------------------------------------


def get_inventory_facility_overview() -> List[Tuple[str, float, float]]:
    """Return (vendor, facility_limit, outstanding_balance) for all inventory-financing vendors."""
    cur = _get_connection().execute(
        "SELECT vendor, facility_limit, outstanding_balance FROM inventory_financing"
    )
    return [(row["vendor"], float(row["facility_limit"]), float(row["outstanding_balance"])) for row in cur.fetchall()]


def get_debt_issuances_after_year(year: int) -> List[Dict[str, float]]:
    """Return a list of debt issuances that mature strictly *after* the provided year (distractor)."""
    cur = _get_connection().execute(
        "SELECT issuance_date, principal, rate, maturity_year FROM debt_issuances WHERE maturity_year > ?",
        (year,),
    )
    rows = cur.fetchall()
    return [
        {
            "issuance_date": row["issuance_date"],
            "principal": float(row["principal"]),
            "rate": float(row["rate"]),
            "maturity_year": int(row["maturity_year"]),
        }
        for row in rows
    ]


# ---------------------------------------------------------------------------
# __all__ so that a wildcard import gives the public toolkit only
# ---------------------------------------------------------------------------
__all__ = [
    # Core tools relevant to the question
    "list_all_obligation_categories",
    "get_category_id",
    "get_total_for_category_id",
    "get_payment_buckets",
    "get_contractual_obligations_total",
    # Distractors
    "get_inventory_facility_overview",
    "get_debt_issuances_after_year",
]
