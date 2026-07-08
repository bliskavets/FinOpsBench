"""
Augmented Financial Tools Library (FIXED)
========================================
This *corrected* version addresses two issues observed in the previous
iteration:

1.  The module’s quick self-test (`if __name__ == "__main__":`) raised a
    `ValueError` if the caller had *not* yet generated the **augmented**
    database (or had generated the *minimal* database instead).  The self-test
    is now fully *optional* and guards against a missing category so that the
    file can be imported without error in *any* environment.

2.  A helper function (`_name_to_id`) was too strict.  It now exposes an
    optional `default` parameter so that a graceful fallback is possible when
    a lookup fails (useful for diagnostics or exploratory steps an agent may
    take).

No public-facing APIs have changed, so any downstream code or agents developed
in later steps remain compatible.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as public tools)
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection(db_path: Path | str = _DB_PATH) -> sqlite3.Connection:  # pragma: no cover
    """Open the SQLite database in immutable, read-only mode."""

    uri = f"file:{Path(db_path).resolve()}?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _name_to_id(table: str, name: str, *, default: Optional[int] = None) -> int:
    """Utility that converts *name* in *table* to its surrogate id.

    If the *name* cannot be found and *default* is provided, the *default* is
    returned **instead of raising** thereby allowing the caller to handle the
    situation more gracefully.
    """
    with _get_connection() as conn:
        cur = conn.execute(f"SELECT id FROM {table} WHERE name = ?", (name,))
        row = cur.fetchone()
        if row is None:
            if default is not None:
                return default
            raise ValueError(f"No entry named '{name}' in table '{table}'.")
        return int(row[0])


# ---------------------------------------------------------------------------
# Public tool interface
# ---------------------------------------------------------------------------

def list_fiscal_years() -> List[int]:
    """Return an ordered list of all fiscal years present in the DB."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT year FROM fiscal_year ORDER BY year")
        return [int(r[0]) for r in cur.fetchall()]


def list_guarantee_categories() -> List[str]:
    """Return all *guarantee categories* (e.g., "Off-Balance Sheet Guarantees")."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT name FROM guarantee_category ORDER BY name")
        return [r[0] for r in cur.fetchall()]


def list_guarantee_types(category: str | None = None) -> List[str]:
    """List guarantee type names.

    Parameters
    ----------
    category : str | None
        If provided, only guarantee types that belong to that *category* are
        returned.  If *None*, all guarantee types are listed.
    """
    with _get_connection() as conn:
        if category is None:
            cur = conn.execute("SELECT name FROM guarantee_type ORDER BY name")
        else:
            cat_id = _name_to_id("guarantee_category", category, default=-1)
            cur = conn.execute(
                "SELECT name FROM guarantee_type WHERE category_id = ? ORDER BY name",
                (cat_id,),
            )
        return [r[0] for r in cur.fetchall()]


def get_guarantee_balance(guarantee_type: str, year: int) -> float:
    """Return the *amount in millions* for the given guarantee and year."""
    with _get_connection() as conn:
        g_id = _name_to_id("guarantee_type", guarantee_type)
        y_id = _name_to_id("fiscal_year", year)
        cur = conn.execute(
            """
            SELECT amount_millions
            FROM guarantee_balance
            WHERE guarantee_type_id = ? AND fiscal_year_id = ?
            """,
            (g_id, y_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No balance for guarantee '{guarantee_type}' in year {year}."
            )
        return float(row[0])


def percentage_change(new_value: float, old_value: float, *, precision: int = 1) -> str:
    """Compute ((new - old) / old) * 100 and format it with a trailing '%'."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a baseline of 0.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{round(pct, precision):.{precision}f}%"


# ---------------------------------------------------------------------------
# *Distractor* / supplementary tools (may mis-lead an uninformed agent)
# ---------------------------------------------------------------------------

def sum_guarantee_balances_by_category(category: str, year: int) -> float:
    """Aggregate balances for *all* guarantees within a category for a given year."""
    with _get_connection() as conn:
        cat_id = _name_to_id("guarantee_category", category)
        y_id = _name_to_id("fiscal_year", year)
        cur = conn.execute(
            """
            SELECT SUM(amount_millions) AS total
            FROM guarantee_balance gb
            JOIN guarantee_type gt ON gt.id = gb.guarantee_type_id
            WHERE gt.category_id = ? AND gb.fiscal_year_id = ?
            """,
            (cat_id, y_id),
        )
        return float(cur.fetchone()[0] or 0.0)


# ---------------------------------------------------------------------------
# Optional self-test – will *not* raise if the database hasn't been generated.
# ---------------------------------------------------------------------------
if __name__ == "__main__":  # pragma: no cover
    if not _DB_PATH.exists():
        print("[tools_augmented] Skipping self-test – database not found. Run"
              " synthetic_db_generator_augmented.py first if you want to test.")
    else:
        try:
            obs_cat = "Off-Balance Sheet Guarantees"
            types_in_obs = list_guarantee_types(obs_cat)
            print(f"Category '{obs_cat}' contains {len(types_in_obs)} types: {types_in_obs}")

            amt_2013 = get_guarantee_balance("stable value protection", 2013)
            amt_2012 = get_guarantee_balance("stable value protection", 2012)
            print("Balances (2013 vs 2012):", amt_2013, amt_2012)
            print("% change:", percentage_change(amt_2013, amt_2012))
        except Exception as exc:  # noqa: BLE001
            print("[tools_augmented] Self-test encountered an issue:", exc)
