import os
import sqlite3
from typing import List

# -----------------------------------------------------------------------------
# tools.py
# -----------------------------------------------------------------------------
# A minimal collection of helper tools that an agent can invoke (via the
# smol-agents Tool abstraction) in order to answer the question:
# "what percentage of the total purchase consideration is comprised of goodwill
#  and identifiable intangibles assets acquired?"
#
# The tools purposefully expose *only* high-level finance-domain concepts rather
# than raw SQL, forcing the agent to chain several tool calls together.  The
# database path can be configured through the environment variable
# `SYNTHETIC_DB_PATH`; if the variable is not set the default path
# "synthetic_finance.db" (created by synthetic_db_generator.py) is used.
# -----------------------------------------------------------------------------

_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


# -----------------------------------------------------------------------------
# Internal helper (NOT exposed as a tool) --------------------------------------
# -----------------------------------------------------------------------------

def _fetch_amount(item_name: str) -> int:
    """Retrieve the numeric amount (in thousands of USD) for the given item."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount FROM purchase_allocations WHERE item = ?;",
        (item_name,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Item '{item_name}' not found in the database")
    return int(row[0])


# -----------------------------------------------------------------------------
# Public tools -----------------------------------------------------------------
# -----------------------------------------------------------------------------

def get_goodwill_amount() -> int:
    """Return the goodwill amount (in thousands of USD) recorded in the purchase-price allocation."""
    return _fetch_amount("goodwill")


def get_identifiable_intangibles_amount() -> int:
    """Return the amount allocated to identifiable intangible assets (in thousands of USD)."""
    return _fetch_amount("identifiable_intangibles_assets_acquired")


def get_total_purchase_consideration_amount() -> int:
    """Return the total purchase consideration amount (in thousands of USD)."""
    return _fetch_amount("total_purchase_consideration")


def sum_amounts(amounts: List[int]) -> int:
    """Return the arithmetic sum of a list of integer amounts."""
    return sum(amounts)


def calculate_percentage(part: int, whole: int) -> str:
    """Return the percentage (rounded to the nearest whole number) of `part` relative to `whole`.

    The result is formatted as a string with a trailing percent sign, e.g. "85%".
    """
    if whole == 0:
        raise ValueError("'whole' cannot be zero when calculating a percentage")
    return f"{round(part / whole * 100)}%"


# List of callables that a smol-agents runtime can introspect.
__all__ = [
    "get_goodwill_amount",
    "get_identifiable_intangibles_amount",
    "get_total_purchase_consideration_amount",
    "sum_amounts",
    "calculate_percentage",
]
