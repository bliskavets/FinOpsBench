"""tools_augmented.py
Extended toolset for the *augmented* synthetic finance database created in
step-5 (synthetic_db_generator_augmented.py).

The philosophy behind this tool file is to force an agent to perform several
hops before it can compute the final answer.  Concretely, the agent must:

1. Discover (or already know) the *human* category name it is searching for –
   e.g. "loss on datacenter and related legal fees".
2. Resolve that human-readable name to the *internal* primary key in the
   `expenses` table (expense_id).
3. Retrieve the year-over-year change figure for that expense *and* for the
   correct fiscal year (2016 in our case) from `yoy_changes`.
4. Retrieve the amortisation period for the same expense from
   `amortization_schedules`.  If the category does not have an explicit
   schedule, the default of 1 year applies (i.e. no amortisation).
5. Combine both pieces of information to work out the original 2015 amount
   (abs(yoy_change) × years).

The tools below expose exactly the primitives required for the above
workflow – and nothing that would short-circuit it.  In addition, a handful of
irrelevant “random metric” getters are provided as potential distractions.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper – returns a *short-lived* read-only connection
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:  # pragma: no cover – trivial helper
    """Return a read-only sqlite3 connection to the augmented database."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# EXPENSE CATEGORY DISCOVERY
# ---------------------------------------------------------------------------

def list_all_expense_categories() -> List[str]:
    """Return **all** human-readable expense categories sorted A-Z."""
    with _get_conn() as con:
        cur = con.execute("SELECT category FROM expenses ORDER BY category ASC;")
        return [row[0] for row in cur.fetchall()]


def search_expense_categories(keyword: str) -> List[str]:
    """Perform a *substring* case-insensitive search over expense categories."""
    kw = f"%{keyword.lower()}%"
    with _get_conn() as con:
        cur = con.execute(
            "SELECT category FROM expenses WHERE LOWER(category) LIKE ? ORDER BY category;",
            (kw,),
        )
        return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# EXPENSE ↔ expense_id MAPPING
# ---------------------------------------------------------------------------

def get_expense_id(category: str) -> Optional[int]:
    """Translate a human category name into its internal *expense_id* key."""
    with _get_conn() as con:
        cur = con.execute(
            "SELECT expense_id FROM expenses WHERE LOWER(category) = LOWER(?);",
            (category,),
        )
        row = cur.fetchone()
        return row[0] if row else None


# ---------------------------------------------------------------------------
# FINANCIAL METRIC RETRIEVAL
# ---------------------------------------------------------------------------

def get_yoy_change(expense_id: int, fiscal_year: int) -> Optional[float]:
    """Return the YoY change (million USD) for *expense_id* and *fiscal_year*.

    Parameters
    ----------
    expense_id : int
        Internal key obtained via `get_expense_id()`.
    fiscal_year : int
        The *later* year of the YoY pair (e.g. 2016 for change 2016 vs 2015).
    """
    with _get_conn() as con:
        cur = con.execute(
            """
            SELECT yoy_change_musd
            FROM   yoy_changes
            WHERE  expense_id = ? AND fiscal_year = ?;
            """,
            (expense_id, fiscal_year),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_amortization_years(expense_id: int) -> int:
    """Return number of amortisation years for the given *expense_id*.

    If no explicit schedule exists, defaults to **1** (i.e. taken in full).
    """
    with _get_conn() as con:
        cur = con.execute(
            "SELECT years FROM amortization_schedules WHERE expense_id = ?;",
            (expense_id,),
        )
        row = cur.fetchone()
        return row[0] if row else 1


# ---------------------------------------------------------------------------
# ADDITIONAL (DISTRACTION) TOOLS – random business metrics
# ---------------------------------------------------------------------------

def list_random_metric_names() -> List[str]:
    """Return names of miscellaneous metrics stored in the DB (noise)."""
    with _get_conn() as con:
        cur = con.execute("SELECT DISTINCT name FROM random_metrics ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_random_metric(name: str, year: int) -> Optional[float]:
    """Fetch an arbitrary metric value (irrelevant to the main task)."""
    with _get_conn() as con:
        cur = con.execute(
            "SELECT value FROM random_metrics WHERE name = ? AND year = ?;",
            (name, year),
        )
        row = cur.fetchone()
        return row[0] if row else None
