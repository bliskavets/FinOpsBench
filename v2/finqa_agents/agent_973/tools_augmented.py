import os
import sqlite3
from typing import List, Tuple, Dict, Any

"""Toolkit (augmented version) that exposes *small, composable* primitives on
   top of the more sophisticated synthetic_finance.db created by
   synthetic_db_generator_augmented.py.

   Design goals:
   • Force an agent to chain several tools in order to solve the task.
   • Provide a few tempting—but irrelevant—helpers that can serve as traps.
   • Guarantee that every atomic piece of information needed to answer the
     target question is obtainable via at least one tool.
"""

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ──────────────────────────────────────────────────────────────────────────────
# Internal helper – read-only connection
# ──────────────────────────────────────────────────────────────────────────────

def _open_conn() -> sqlite3.Connection:
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic DB not found at {DB_PATH}. Generate it first." )
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ──────────────────────────────────────────────────────────────────────────────
# TOOL 1 ─ Fetch the PK of a plan category by name
# ──────────────────────────────────────────────────────────────────────────────

def fetch_plan_id(plan_name: str) -> int:
    """Return the *plan_id* that corresponds to the human-readable name.

    Example: fetch_plan_id("defined benefit")  → 2
    """
    query = "SELECT plan_id FROM plan_categories WHERE name = ?"
    with _open_conn() as conn:
        cur = conn.execute(query, (plan_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown plan name: {plan_name!r}")
    return int(row[0])

# ──────────────────────────────────────────────────────────────────────────────
# TOOL 2 ─ List region_ids based on whether they are US or non-US
# ──────────────────────────────────────────────────────────────────────────────

def list_regions_by_us_flag(is_us: bool) -> List[int]:
    """Return a list of region_id values that match the *is_us* flag."""
    flag_int = 1 if is_us else 0
    query = "SELECT region_id FROM regions WHERE is_us = ? ORDER BY region_id"
    with _open_conn() as conn:
        rows = conn.execute(query, (flag_int,)).fetchall()
    return [r[0] for r in rows]

# ──────────────────────────────────────────────────────────────────────────────
# TOOL 3 ─ Fetch a single expense record (local currency)
# ──────────────────────────────────────────────────────────────────────────────

def get_expense_local(plan_id: int, region_id: int, fiscal_year: int) -> Tuple[float, str]:
    """Return (amount_local, currency_code) for the triple provided."""
    query = (
        "SELECT amount_local, currency_code FROM expenses "
        "WHERE plan_id = ? AND region_id = ? AND fiscal_year = ?"
    )
    with _open_conn() as conn:
        row = conn.execute(query, (plan_id, region_id, fiscal_year)).fetchone()
    if row is None:
        raise ValueError(
            f"No expense for plan_id={plan_id}, region_id={region_id}, year={fiscal_year}"
        )
    return float(row[0]), str(row[1])

# ──────────────────────────────────────────────────────────────────────────────
# TOOL 4 ─ Obtain USD conversion rate
# ──────────────────────────────────────────────────────────────────────────────

def get_fx_rate(fiscal_year: int, currency_code: str) -> float:
    """Return *usd_per_unit* for the currency in that year.

    Raises ValueError when the FX rate isn’t available.
    """
    query = (
        "SELECT usd_per_unit FROM fx_rates WHERE fiscal_year = ? AND currency_code = ?"
    )
    with _open_conn() as conn:
        row = conn.execute(query, (fiscal_year, currency_code)).fetchone()
    if row is None:
        raise ValueError(
            f"FX rate for {currency_code} in {fiscal_year} not found in database." )
    return float(row[0])

# ──────────────────────────────────────────────────────────────────────────────
# TOOL 5 ─ Convert local amount → USD
# ──────────────────────────────────────────────────────────────────────────────

def convert_to_usd(amount_local: float, usd_per_unit: float) -> float:
    """Simple multiplication helper to convert local-currency *amount_local* (in
    millions) to USD millions using *usd_per_unit*."""
    return round(amount_local * usd_per_unit, 4)  # keep more precision at this step

# ──────────────────────────────────────────────────────────────────────────────
# TOOL 6 ─ Compute percentage change (same as in non-augmented env)
# ──────────────────────────────────────────────────────────────────────────────

def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Return ((new−old)/old)*100 rounded to 1 decimal place."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute % change because old value is 0.")
    pct = (new_value - old_value) / old_value * 100
    return round(pct, 1)

# ──────────────────────────────────────────────────────────────────────────────
# TOOL 7 ─ Red-herring convenience – list all expense rows for a year
#           (This tool *looks* handy but forces extra parsing / filtering.)
# ──────────────────────────────────────────────────────────────────────────────

def dump_expenses_for_year(fiscal_year: int) -> List[Dict[str, Any]]:
    """Return every expense row for *fiscal_year* as a list of dicts.

    This tool is intentionally verbose and contains a lot of irrelevant data.
    It can lure an under-strategic agent into processing way too much info.
    """
    q = "SELECT plan_id, region_id, amount_local, currency_code FROM expenses WHERE fiscal_year = ?"
    with _open_conn() as conn:
        rows = conn.execute(q, (fiscal_year,)).fetchall()
    return [
        {
            "plan_id": row[0],
            "region_id": row[1],
            "amount_local": row[2],
            "currency_code": row[3],
        }
        for row in rows
    ]

# Public export list (tools that an agent can import *)
__all__: Tuple[str, ...] = (
    "fetch_plan_id",
    "list_regions_by_us_flag",
    "get_expense_local",
    "get_fx_rate",
    "convert_to_usd",
    "calculate_percentage_change",
    # red-herring helper
    "dump_expenses_for_year",
)
