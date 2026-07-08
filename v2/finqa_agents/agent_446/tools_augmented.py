"""tools_augmented.py
---------------------------------------------------
Higher-level, human-readable helper functions that sit
on top of the *augmented* synthetic database created
by `synthetic_db_generator_augmented.py` (step 5).

All public functions are intended to be exposed to an
LLM-style agent as *tools*.  None of them expose raw
SQL; they provide small, domain-motivated building
blocks that an agent can compose to reach the final
answer.

The correct answer (growth rate in the balance of
unrecognised tax benefits during 2011) can still be
obtained, but requires at least two hops, e.g.:

    1. get_beginning_balance(2011)
    2. compute_ending_balance_from_components(2011)
    3. compute_percentage_change(...)

Extra convenience / distractor tools are included to
increase the branching factor.
"""

from __future__ import annotations

import os
import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Configuration – DB location
# ---------------------------------------------------------------------------

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _query(sql: str, params: Tuple | List = ()) -> List[Tuple]:
    """Run *sql* with *params* against the SQLite DB and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _get_single_value(sql: str, params: Tuple | List = ()) -> int:
    rows = _query(sql, params)
    if not rows:
        raise KeyError("No record found for query parameters: %s" % (params,))
    return int(rows[0][0])

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

# 1️⃣  Basic look-ups --------------------------------------------------------

def get_beginning_balance(year: int) -> int:
    """Return the *beginning* balance (in thousands of USD) for *year*."""
    return _get_single_value(
        """
        SELECT amount
          FROM unrecognized_tax_components
         WHERE year = ? AND LOWER(component_name) = 'beginning balance'
        """,
        (year,),
    )


def get_explicit_ending_balance(year: int) -> int:
    """Return the *explicit* ending balance stored in the DB for *year*.

    Note: The same figure can also be reconstructed from individual
    components (see `compute_ending_balance_from_components`).
    """
    return _get_single_value(
        """
        SELECT amount
          FROM unrecognized_tax_components
         WHERE year = ? AND LOWER(component_name) = 'ending balance'
        """,
        (year,),
    )


# 2️⃣  Component-level granularity -----------------------------------------

def list_components(year: int) -> List[str]:
    """Return a list of *component names* recorded for *year* (case preserved)."""
    rows = _query(
        """SELECT DISTINCT component_name
                 FROM unrecognized_tax_components
                WHERE year = ?
                  AND LOWER(component_name) NOT IN ('beginning balance')
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_component_amount(year: int, component_name: str) -> int:
    """Fetch the *magnitude* (always positive) of *component_name* in *year*."""
    return _get_single_value(
        """
        SELECT amount
          FROM unrecognized_tax_components
         WHERE year = ? AND LOWER(component_name) = LOWER(?)
        """,
        (year, component_name),
    )


def get_component_sign(component_name: str) -> int:
    """Return +1, −1 or 0 as recorded in `tax_component_signs` table."""
    return _get_single_value(
        """
        SELECT effect_sign
          FROM tax_component_signs
         WHERE LOWER(component_name) = LOWER(?)
        """,
        (component_name,),
    )


# 3️⃣  Derived metrics ------------------------------------------------------

def compute_ending_balance_from_components(year: int, exclude_decoys: bool = False) -> int:
    """Reconstruct the *ending* balance for *year* by applying component signs.

    Steps:
        • start with *beginning balance*
        • iterate over all components whose sign is non-zero (effect_sign)
        • sum beginning + Σ(sign × amount)

    If *exclude_decoys* is True, components whose sign is NULL/None will be
    ignored (none in the current dataset, but reserved for future use).
    """
    begin = get_beginning_balance(year)

    # Fetch all components *with* their sign in a single query to save round-trips
    rows = _query(
        """
        SELECT uc.component_name, uc.amount, tcs.effect_sign
          FROM unrecognized_tax_components uc
          JOIN tax_component_signs tcs
            ON uc.component_name = tcs.component_name
         WHERE uc.year = ?
           AND LOWER(uc.component_name) NOT IN ('beginning balance', 'ending balance')
        """,
        (year,),
    )

    total_adjustment = 0
    for comp_name, amount, sign in rows:
        # Optionally drop components with a NULL sign (decoys in future versions)
        if exclude_decoys and sign is None:
            continue
        total_adjustment += sign * amount

    return begin + total_adjustment


# 4️⃣  Aggregated helper metrics (distractors) -----------------------------

def get_total_positive_adjustments(year: int) -> int:
    """Sum of *positive-effect* components (sign = +1) for *year*."""
    return _get_single_value(
        """
        SELECT COALESCE(SUM(amount), 0)
          FROM unrecognized_tax_components uc
          JOIN tax_component_signs sc ON uc.component_name = sc.component_name
         WHERE uc.year = ? AND sc.effect_sign = +1
        """,
        (year,),
    )


def get_total_negative_adjustments(year: int) -> int:
    """Absolute sum (positive magnitude) of *negative-effect* components (sign = −1)."""
    return _get_single_value(
        """
        SELECT COALESCE(SUM(amount), 0)
          FROM unrecognized_tax_components uc
          JOIN tax_component_signs sc ON uc.component_name = sc.component_name
         WHERE uc.year = ? AND sc.effect_sign = -1
        """,
        (year,),
    )


# 5️⃣  Generic percentage-change utility -----------------------------------

def compute_percentage_change(original_amount: int, new_amount: int, decimals: int = 1) -> str:
    """Return percentage change `((new-original)/original)*100` as a string.

    The result is rounded *HALF_UP* to the requested number of decimal places
    and suffixed by a percent sign, e.g. "4.3%".
    """
    if original_amount == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of zero.")

    pct = (Decimal(new_amount) - Decimal(original_amount)) / Decimal(original_amount) * Decimal(100)
    quant_str = "0." + "0" * (decimals - 1) + "1" if decimals > 0 else "1"
    pct_rounded = pct.quantize(Decimal(quant_str), rounding=ROUND_HALF_UP)
    return f"{pct_rounded}%"