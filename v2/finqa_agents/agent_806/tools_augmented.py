"""tools_augmented.py

Extended set of high-level helper functions ("tools") that an agent can use
against the *augmented* synthetic_finance.db schema produced by
`synthetic_db_generator_augmented.py`.

The goals for this module are:
1. Keep the agent totally decoupled from SQL / schema details.
2. Expose only small, orthogonal capabilities so that a correct reasoning
   chain requires multiple tool invocations.
3. Provide a few irrelevant / potentially misleading helpers to increase
   task complexity.

All helpers are stateless – they open a fresh SQLite connection, run their
query / computation, close the connection and return a native Python value
(usually a float or list).
"""
from __future__ import annotations

import sqlite3
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools) -----------------------------------
# ---------------------------------------------------------------------------

def _fetchall(sql: str, params: Tuple = ()) -> List[Tuple]:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()


def _fetch_single(sql: str, params: Tuple = ()):  # returns first column only
    rows = _fetchall(sql, params)
    if not rows:
        raise ValueError(f"Query returned no data for params {params}")
    return rows[0][0]


# ---------------------------------------------------------------------------
# TOOLS – *document every single one!* --------------------------------------
# ---------------------------------------------------------------------------


def list_all_segments() -> List[str]:
    """Return a list with the human-readable names of all business segments
    stored in the database (order is arbitrary).
    """
    rows = _fetchall("SELECT segment_name FROM segments;")
    return [r[0] for r in rows]


def get_expense_for_segment(year: int, segment_name: str, category: str) -> float:
    """Return the expense amount for a given `segment_name` in `year` that
    belongs to the provided `category` (case insensitive match).

    If there is no matching record, the function returns 0.0 – this keeps the
    aggregation logic in the agent simple (no need for try/except around
    missing data).
    """
    sql = (
        """
        SELECT COALESCE(SUM(f.amount), 0.0)
        FROM expense_fact f
        JOIN fiscal_years y ON y.year_id = f.year_id
        JOIN segments s      ON s.segment_id = f.segment_id
        JOIN expense_categories c ON c.cat_id = f.cat_id
        WHERE y.fiscal_year = ?
          AND lower(s.segment_name) = lower(?)
          AND lower(c.category_name) = lower(?);
        """
    )
    return float(_fetch_single(sql, (year, segment_name, category)))


def get_category_total(year: int, category: str) -> float:
    """Return the *total* expense across *all* segments for a given `category`
    (e.g. "Severance and Other Benefits") in the specified fiscal `year`.
    """
    sql = (
        """
        SELECT COALESCE(SUM(f.amount), 0.0)
        FROM expense_fact f
        JOIN fiscal_years y       ON y.year_id = f.year_id
        JOIN expense_categories c ON c.cat_id = f.cat_id
        WHERE y.fiscal_year = ?
          AND lower(c.category_name) = lower(?);
        """
    )
    return float(_fetch_single(sql, (year, category)))


# ------------------------  mathematical helpers  ---------------------------


def calculate_percentage_decrease(old_value: float, new_value: float) -> float:
    """Calculate the percentage *decrease* from `old_value` to `new_value`.
    Positive output means the value went down.  Result is rounded to 2 dp.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from 0.")
    pct = (old_value - new_value) / old_value * 100
    return round(pct, 2)


def sum_numbers(numbers: List[float]) -> float:
    """Return the arithmetic sum of all floats in the `numbers` list.  Mainly
    provided so the agent can aggregate several `get_expense_for_segment`
    calls itself, if it opts for that route.
    """
    return float(sum(numbers))


# ---------------------  purposely distracting tools  -----------------------


def get_marketing_expense(year: int) -> float:
    """Return the company-wide marketing expense for the requested fiscal
    `year`.  This figure is *irrelevant* to the severance question but may
    look tempting.
    """
    return get_category_total(year, "Marketing Expense")


def get_asset_contract_actions_total(year: int) -> float:
    """Return the total amount recorded under "Asset and Contract Actions" for
    the given `year` – again, unrelated to the core query but present in the
    dataset.
    """
    return get_category_total(year, "Asset and Contract Actions")
