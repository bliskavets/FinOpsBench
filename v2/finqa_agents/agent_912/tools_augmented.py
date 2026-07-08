"""tools_augmented.py — Public interface of callable helper functions that an
agent can invoke in order to retrieve information from the *augmented* synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

All functions are intentionally small, deterministic and side-effect free so
that they can serve as reliable tools for programmatic LLM agents.
"""
from __future__ import annotations

import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Dict, List

# ---------------------------------------------------------------------------
# Constant – location of the SQLite DB file (relative to CWD)
# ---------------------------------------------------------------------------
DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper – never exposed to the agent directly
# ---------------------------------------------------------------------------

def _query_rows(sql: str, params: tuple = ()) -> List[tuple]:
    """Execute *sql* (read-only) against the finance DB and return *all* rows.
    The connection is opened in immutable read-only mode and closed
    immediately in order to guarantee purity of the public helpers.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at {DB_PATH.resolve()} – make sure the "
            "synthetic_db_generator_augmented.py script has been executed first."
        )

    # `immutable=1` → SQLite opens file read-only and refuses writes
    conn = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro&immutable=1", uri=True)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tool functions (exported) – these are the *only* callables an agent
# is allowed to use.  Doc-strings serve both as runtime documentation and as
# natural-language hints for LLMs.
# ---------------------------------------------------------------------------


def list_period_labels() -> List[str]:
    """Return all period *labels* that exist in the database, ordered by date.
    Example of a label: "balance at september 30 2011".  These labels are the
    human-readable descriptors that appear in the original financial note.
    """
    rows = _query_rows("SELECT label FROM periods ORDER BY period_date")
    return [r[0] for r in rows]


def list_components() -> List[str]:
    """Return the list of component names that unrecognised tax benefit balances
    are broken down into.  One of these components is usually named "Gross".
    """
    rows = _query_rows("SELECT name FROM components ORDER BY id")
    return [r[0] for r in rows]


def list_component_balances_for_period(period_label: str) -> List[Dict[str, int]]:
    """Return a list with one dictionary per *component* for the provided
    *period_label*.  Each dict contains:
        • component – component name (e.g. "Gross", "State portion", …)
        • amount    – integer amount (thousands of USD)
    Raises
    ------
    ValueError if the *period_label* does not exist uniquely.
    """
    rows = _query_rows(
        """
        SELECT c.name, u.amount
        FROM periods  p
        JOIN unrecognized_tax_benefit_balances u ON u.period_id = p.id
        JOIN components c                         ON c.id        = u.component_id
        WHERE lower(p.label) = lower(?)
        ORDER BY c.id
        """,
        (period_label,),
    )
    if not rows:
        raise ValueError(f"Unknown period label: {period_label!r}")

    return [{"component": name, "amount": amt} for (name, amt) in rows]


def get_component_balance(period_label: str, component_name: str) -> int:
    """Return the *amount* (int, thousands USD) for the specified
    (*period_label*, *component_name*) pair.

    Both parameters are matched case-insensitively against their respective
    reference tables.  If no unique match is found a ValueError is raised.
    """
    rows = _query_rows(
        """
        SELECT u.amount
        FROM periods  p
        JOIN unrecognized_tax_benefit_balances u ON u.period_id = p.id
        JOIN components c                         ON c.id        = u.component_id
        WHERE lower(p.label) = lower(?)
          AND lower(c.name)  = lower(?)
        """,
        (period_label, component_name),
    )
    if not rows:
        raise ValueError(
            f"No balance found for period {period_label!r} and component {component_name!r}."
        )
    if len(rows) > 1:
        # Should not happen given schema constraints but guard anyway
        raise ValueError(
            "Unexpected data duplication: multiple balances found for the given keys."
        )
    return rows[0][0]  # integer


def compute_percentage_change(old_amount: int, new_amount: int, rounding: str = "nearest") -> str:
    """Compute the percentage change from *old_amount* → *new_amount* and return
    it as a human-friendly string (e.g. "63%").

    Parameters
    ----------
    old_amount, new_amount : int
        Monetary amounts expressed in the same units.
    rounding : {"nearest", "floor", "ceiling"}
        Policy for rounding to whole-percent:
          • nearest  – traditional HALF-UP rounding (default)
          • floor    – always round down (towards −∞)
          • ceiling  – always round up  (towards +∞)
    """
    if old_amount == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of 0.")

    pct = (Decimal(new_amount) - Decimal(old_amount)) / Decimal(old_amount) * Decimal(100)

    if rounding == "nearest":
        pct = pct.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    elif rounding == "floor":
        pct = pct.quantize(Decimal("1"), rounding="ROUND_FLOOR")
    elif rounding == "ceiling":
        pct = pct.quantize(Decimal("1"), rounding="ROUND_CEILING")
    else:
        raise ValueError("Invalid rounding option. Use 'nearest', 'floor', or 'ceiling'.")

    return f"{int(pct)}%"

# ---------------------------------------------------------------------------
# Additional (possibly distracting) helper
# ---------------------------------------------------------------------------

def compute_absolute_change(old_amount: int, new_amount: int) -> int:
    """Return the *absolute* change (new − old).  This helper is *not* required
    to answer the task but it may look attractive to an agent that misreads
    the prompt.
    """
    return new_amount - old_amount
