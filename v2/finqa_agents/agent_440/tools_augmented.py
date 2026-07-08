"""Augmented toolset for interacting with the synthetic finance database.

The database structure (see `synthetic_db_generator_augmented.py`) intentionally
spreads the information required to answer the question across several tables
and adds plenty of distracting data.  The functions in this file expose a set
of *business-level* utilities – **not raw SQL access** – that an autonomous
agent can chain together in order to reason about the figures.

The minimum successful path for the task “What is the pre-tax aggregate net
unrealized loss in 2007?” is:

1. `get_reporting_period_id(2007)`                       ➜   *period_id*
2. `get_metric_after_tax_amount(period_id, "UNREALIZED_LOSS")`
3. `get_metric_tax_effect(period_id, "UNREALIZED_LOSS")`
4. `compute_pre_tax_amount(after_tax, tax_effect)`       ➜   *answer*

To increase the search space we also expose a handful of **decoy tools** that
return real – yet irrelevant – values.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_PATH = Path("synthetic_finance.db")  # default name used by the generator

# ---------------------------------------------------------------------------
# Internal helper (NOT meant to be used directly by the agent)
# ---------------------------------------------------------------------------

def _query_one(query: str, params: tuple) -> Optional[float]:
    """Run a SQL query that is expected to return *one* row with *one* column.

    Returns None if no row is found.  All numbers in the DB are stored as REAL
    and are therefore returned as Python ``float``.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found – run the synthetic DB generator first."
        )

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def _query_many(query: str, params: tuple) -> List[tuple]:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found – run the synthetic DB generator first."
        )
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def get_reporting_period_id(fiscal_year: int) -> int:
    """Return the *period_id* that corresponds to the given fiscal year.

    Parameters
    ----------
    fiscal_year : int
        Example: 2007

    Returns
    -------
    int
        Surrogate key used internally by the DB. Raises ``ValueError`` if the
        year cannot be found.
    """
    pid = _query_one(
        "SELECT period_id FROM reporting_periods WHERE fiscal_year = ?;", (fiscal_year,)
    )
    if pid is None:
        raise ValueError(f"No reporting period found for fiscal year {fiscal_year}.")
    return int(pid)


def list_metric_codes(period_id: int) -> List[str]:
    """List *all* metric codes that are recorded for the given reporting period.

    The result can help an agent discover which codes are available before
    fetching an individual metric.  The list may contain many irrelevant codes.
    """
    rows = _query_many(
        "SELECT DISTINCT metric_code FROM unrealised_losses WHERE period_id = ?;",
        (period_id,),
    )
    return [r[0] for r in rows]


def get_metric_after_tax_amount(period_id: int, metric_code: str) -> float:
    """Retrieve the *after-tax* amount for a specific metric in a given period.

    Parameters
    ----------
    period_id : int
        Primary key obtained from ``get_reporting_period_id``.
    metric_code : str
        For the current task the relevant code is ``"UNREALIZED_LOSS"``.

    Returns
    -------
    float
        Amount in *millions of USD*.
    """
    amt = _query_one(
        """
        SELECT amount_million
          FROM unrealised_losses
         WHERE period_id = ?
           AND metric_code = ?
           AND after_tax_flag = 1;
        """,
        (period_id, metric_code),
    )
    if amt is None:
        raise ValueError(
            f"No after-tax amount found for metric '{metric_code}' in period {period_id}."
        )
    return float(amt)


def get_metric_tax_effect(period_id: int, metric_code: str) -> float:
    """Return the *tax effect* associated with a metric for a given period.

    A positive number represents a tax provision; a negative number represents
    a tax benefit.
    """
    tax = _query_one(
        """
        SELECT tax_effect_million
          FROM tax_impacts
         WHERE period_id = ?
           AND metric_code = ?;
        """,
        (period_id, metric_code),
    )
    if tax is None:
        raise ValueError(
            f"No tax effect found for metric '{metric_code}' in period {period_id}."
        )
    return float(tax)


def compute_pre_tax_amount(after_tax_amount: float, tax_effect: float) -> float:
    """Convert an after-tax amount to its pre-tax equivalent.

    Pre-tax = after-tax  +  tax effect
    """
    return round(after_tax_amount + tax_effect, 1)

# ---------------------------------------------------------------------------
# --------------  DEC0Y / Distractor tools (not needed for the answer) -------
# ---------------------------------------------------------------------------

def get_fx_gain_after_tax(period_id: int) -> float:
    """(Distractor) Return the after-tax FX gain for a period if recorded."""
    # Might not exist; ignore the after_tax_flag for simplicity here.
    amt = _query_one(
        "SELECT amount_million FROM unrealised_losses WHERE period_id = ? AND metric_code = 'FX_GAIN';",
        (period_id,),
    )
    if amt is None:
        raise ValueError(f"No FX_GAIN recorded for period {period_id}.")
    return float(amt)


def get_random_noise_metric(period_id: int) -> float:
    """(Distractor) Pick the first noise metric amount for demonstration purposes."""
    rows = _query_many(
        "SELECT amount_million FROM unrealised_losses WHERE period_id = ? AND metric_code != 'UNREALIZED_LOSS' LIMIT 1;",
        (period_id,),
    )
    if not rows:
        raise ValueError("No noise metrics found – DB generation issue?")
    return float(rows[0][0])
