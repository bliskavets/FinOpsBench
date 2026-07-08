"""tools_augmented.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
High-level functions ("tools") that an agent can invoke while reasoning over the
augmented synthetic finance database created by
`synthetic_db_generator_augmented.py`.

Every tool is deliberately narrow in scope and hides the underlying SQL so that
LLM agents need to compose several calls – together with their own arithmetic –
to arrive at the final solution.  A handful of *distractor* utilities are also
included to enlarge the action space and make tool selection less trivial.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default path used by the generator

# -----------------------------------------------------------------------------
# Internal helpers
# -----------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple | list = ()) -> Optional[sqlite3.Row]:
    """Run a query that is expected to return at most one row and return that row."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # access columns by name
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: tuple | list = ()) -> List[sqlite3.Row]:
    """Run a query that may return multiple rows and return them all."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# -----------------------------------------------------------------------------
# Core domain-specific tools
# -----------------------------------------------------------------------------

def get_yearly_rental_payment(year_label: str) -> int:
    """Return the future minimum rental payment (in thousands) for the given label.

    Parameters
    ----------
    year_label : str
        Either a calendar year like "2011" or a special disclosure label such as
        "thereafter".

    Returns
    -------
    int
        Dollar amount *in thousands* committed for that label.
    """
    row = _fetch_one(
        "SELECT amount_thousands FROM rental_payments_yearly WHERE year_label = ?;",
        (year_label,),
    )
    if row is None:
        raise ValueError(f"No rental-payment data found for label '{year_label}'.")
    return int(row["amount_thousands"])


def list_year_labels_for_period(period_name: str) -> List[str]:
    """Return the list of `year_label` values that belong to the given period.

    The mapping between *logical* periods (e.g. "next_24_months") and individual
    yearly rows is stored in the `period_composition` bridge table.
    """
    rows = _fetch_all(
        """
        SELECT y.year_label
        FROM payment_periods p
        JOIN period_composition pc ON pc.period_id = p.id
        JOIN rental_payments_yearly y ON y.id = pc.year_id
        WHERE p.period_name = ?
        ORDER BY y.year_label;
        """,
        (period_name,),
    )
    return [r["year_label"] for r in rows]


def get_total_payment_for_period(period_name: str) -> int:
    """Return the *pre-computed* aggregate amount (in thousands) for a period.

    If the requested period is not materialised in the `rental_payment_summaries`
    table, a `ValueError` is raised.  Agents may then decide to fall back to
    `list_year_labels_for_period` + `get_yearly_rental_payment` to derive the
    total themselves, thereby demonstrating multi-step reasoning.
    """
    row = _fetch_one(
        "SELECT total_amount_thousands FROM rental_payment_summaries WHERE period_name = ?;",
        (period_name,),
    )
    if row is None:
        raise ValueError(
            "Summary amount for period '{period_name}' is not available; "
            "consider summing over its constituent years instead."
        )
    return int(row["total_amount_thousands"])


def get_overall_future_total() -> int:
    """Return the grand total of *all* future minimum rental payments (in thousands)."""
    return get_total_payment_for_period("future_total")

# -----------------------------------------------------------------------------
# Distractor / additional utilities – these are *not* required for the answer
# -----------------------------------------------------------------------------

def describe_payment_period(period_name: str) -> str:
    """Return the free-text description of a logical payment period."""
    row = _fetch_one(
        "SELECT description FROM payment_periods WHERE period_name = ?;", (period_name,)
    )
    if row is None:
        raise ValueError(f"No period named '{period_name}' found.")
    return str(row["description"] or "")


def get_fx_rate(currency_code: str) -> float:
    """Return the most recent FX rate for a given currency *code* (e.g. 'EUR')."""
    row = _fetch_one(
        """
        SELECT rate
        FROM fx_rates
        WHERE currency_code = ?
        ORDER BY as_of DESC
        LIMIT 1;
        """,
        (currency_code.upper(),),
    )
    if row is None:
        raise ValueError(f"No FX rate available for currency '{currency_code}'.")
    return float(row["rate"])
