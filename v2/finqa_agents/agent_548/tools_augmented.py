"""tools_augmented.py – Corrected/robust helper-tool layer for the *augmented* (or
minimal) synthetic finance database.

Key fixes w.r.t. previous version
---------------------------------
1. `get_total_minimum_lease_payments()` now gracefully falls back to the *minimal*
   schema (`lease_payments` table) when the richer `lease_aggregates` table is
   absent or the desired aggregate row is missing.  This makes the tool usable
   regardless of which DB generator (minimal vs. augmented) was executed
   beforehand.
2. No other behaviour changes – the public API that agents rely on is preserved.

NOTE:  The module still purposefully exposes a few *distractor* tools that are
irrelevant for answering the lease-percentage question.  Agents must decide
which ones are helpful.
"""
from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Optional

# ---------------------------------------------------------------------------
#  Internal helpers – NOT intended for direct agent consumption
# ---------------------------------------------------------------------------
_DB_ENV = "SYNTHETIC_DB_PATH"
_DEFAULT_DB = "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection to whatever DB is on disk."""
    db_path = os.getenv(_DB_ENV, _DEFAULT_DB)
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _table_exists(cur: sqlite3.Cursor, table_name: str) -> bool:
    cur.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?;",
        (table_name,),
    )
    return cur.fetchone() is not None


# ---------------------------------------------------------------------------
#  TOOL 1 – list_year_labels
# ---------------------------------------------------------------------------

def list_year_labels(minimum_only: bool = True) -> List[str]:
    """Return year labels that have (optionally) minimum-amount records."""

    query = (
        """
        SELECT DISTINCT ly.year_label
          FROM lease_years ly
          JOIN lease_amounts la ON la.year_id = ly.id
         WHERE la.amount_type = 'minimum'
        """
        if minimum_only
        else "SELECT year_label FROM lease_years"
    )

    with _get_connection() as conn:
        cur = conn.cursor()
        if not _table_exists(cur, "lease_years"):
            # Minimal DB – just use the labels from *lease_payments*
            cur.execute("SELECT label FROM lease_payments;")
            return [r[0] for r in cur.fetchall()]

        cur.execute(query)
        return [r[0] for r in cur.fetchall()]


# ---------------------------------------------------------------------------
#  TOOL 2 – list_categories
# ---------------------------------------------------------------------------

def list_categories() -> List[str]:
    """Return the available lease categories (operating, capital)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        if _table_exists(cur, "lease_categories"):
            cur.execute("SELECT name FROM lease_categories ORDER BY name;")
            return [r[0] for r in cur.fetchall()]
        # Fallback to minimal schema – categories are fixed
        return ["capital", "operating"]


# ---------------------------------------------------------------------------
#  TOOL 3 – get_minimum_lease_amount
# ---------------------------------------------------------------------------

def get_minimum_lease_amount(year_label: str, category: str) -> Optional[float]:
    """Return the minimum lease payment for *year_label* & *category*."""
    category = category.lower()
    if category not in {"operating", "capital"}:
        raise ValueError("category must be 'operating' or 'capital'")

    with _get_connection() as conn:
        cur = conn.cursor()
        if _table_exists(cur, "lease_amounts"):
            sql = (
                """
                SELECT la.amount_value
                  FROM lease_amounts la
                  JOIN lease_years ly  ON ly.id  = la.year_id
                  JOIN lease_categories lc ON lc.id = la.category_id
                 WHERE ly.year_label = ?
                   AND lc.name       = ?
                   AND la.amount_type = 'minimum';
                """
            )
            cur.execute(sql, (year_label, category))
            row = cur.fetchone()
            return row[0] if row else None

        # minimal DB fallback
        cur.execute(
            "SELECT operating, capital FROM lease_payments WHERE label = ?;",
            (year_label,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        op, cap = row
        return op if category == "operating" else cap


# ---------------------------------------------------------------------------
#  TOOL 4 – get_total_minimum_lease_payments
# ---------------------------------------------------------------------------

def get_total_minimum_lease_payments(component: str = "both") -> float:
    """Return aggregate *total minimum lease payments*.

    component ∈ {"operating", "capital", "both"}
    """
    if component not in {"operating", "capital", "both"}:
        raise ValueError("component must be 'operating', 'capital', or 'both'")

    # Preferred path – use pre-calculated aggregates (augmented DB)
    mapping = {
        "operating": "total_minimum_operating",
        "capital": "total_minimum_capital",
        "both": "total_minimum_both",
    }
    desc = mapping[component]

    with _get_connection() as conn:
        cur = conn.cursor()
        if _table_exists(cur, "lease_aggregates"):
            cur.execute(
                "SELECT amount_value FROM lease_aggregates WHERE description = ?;",
                (desc,),
            )
            row = cur.fetchone()
            if row is not None:
                return row[0]
        # -----------------------------------------------------------------
        # Fallback – minimal DB (no lease_aggregates table)
        # -----------------------------------------------------------------
        if _table_exists(cur, "lease_payments"):
            cur.execute(
                "SELECT operating, capital FROM lease_payments WHERE label = 'total_minimum_lease_payments';"
            )
            row = cur.fetchone()
            if row is None:
                raise RuntimeError("total_minimum_lease_payments row missing in lease_payments table")
            op, cap = row
            if component == "operating":
                return op
            if component == "capital":
                return cap
            return op + cap

        raise RuntimeError("Unable to locate total minimum lease payment information in DB")


# ---------------------------------------------------------------------------
#  TOOL 5 – get_capital_interest_amount  (distractor)
# ---------------------------------------------------------------------------

def get_capital_interest_amount() -> float:
    """Return *amount representing interest* for capital leases (distractor)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        if not _table_exists(cur, "lease_amounts"):
            return 0.0  # minimal DB has no such detail
        sql = (
            """
            SELECT la.amount_value
              FROM lease_amounts la
              JOIN lease_years ly ON ly.id = la.year_id
              JOIN lease_categories lc ON lc.id = la.category_id
             WHERE ly.year_label = 'amount_representing_interest'
               AND lc.name       = 'capital'
               AND la.amount_type = 'interest';
            """
        )
        cur.execute(sql)
        row = cur.fetchone()
        return row[0] if row else 0.0


# ---------------------------------------------------------------------------
#  TOOL 6 – list_misc_expenses  (irrelevant distraction)
# ---------------------------------------------------------------------------

def list_misc_expenses(limit: int = 10) -> List[Dict[str, float]]:
    """Return up to *limit* rows from the dummy *misc_expenses* table."""
    with _get_connection() as conn:
        cur = conn.cursor()
        if not _table_exists(cur, "misc_expenses"):
            return []
        cur.execute(
            "SELECT expense_label, amount FROM misc_expenses LIMIT ?;",
            (limit,),
        )
        rows = cur.fetchall()
        return [{"label": r[0], "amount": r[1]} for r in rows]


# ---------------------------------------------------------------------------
#  Quick self-test (only runs when executing this file directly)
# ---------------------------------------------------------------------------
if __name__ == "__main__":  # pragma: no cover
    print("Year labels          :", list_year_labels())
    print("Categories           :", list_categories())
    print("2009 operating (MM $):", get_minimum_lease_amount("2009", "operating"))
    print("2009 capital   (MM $):", get_minimum_lease_amount("2009", "capital"))
    print("Total minimum (both) :", get_total_minimum_lease_payments("both"))
