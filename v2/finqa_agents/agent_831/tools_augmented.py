"""
Extended tool-set for the *augmented* synthetic_finance.db produced in
`synthetic_db_generator_augmented.py`.

Guiding principles
------------------
1.  Tools expose *small*, composable pieces of information so that an agent has
    to chain several of them to arrive at the final answer.
2.  A few extra (distractor) helpers are included – they look useful but are in
    fact irrelevant for the current question.  This encourages exploration and
    raises the likelihood of sub-optimal tool selection by weak agents.
3.  **No helper discloses the final answer directly.**

Database recap (see generator for full details)
==============================================
Tables
------
1. obligation_types(id PK, name UNIQUE)
2. commitment_amounts(id PK, obligation_type_id FK, period, amount_usd)
3. company_meta(key PK, value)           # noise only

Period labels present in the DB (lower-case)
-------------------------------------------
- "total"   –  grand total across all years for a given obligation type
- "<1yr"
- "1-3yr"
- "3-5yr"
- ">5yr"
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal – DB connection helper (read-only)
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* connection to the finance DB."""
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tools – Every function below is meant to be callable by an agent.
# ---------------------------------------------------------------------------

def list_all_obligation_type_names() -> List[str]:
    """Return a list with the exact names of every obligation type present."""
    sql = "SELECT name FROM obligation_types ORDER BY name"
    with _get_connection() as conn:
        names = [row[0] for row in conn.execute(sql)]
    return names


def get_obligation_type_id(obligation_name: str) -> Optional[int]:
    """Translate an obligation *name* into its numeric identifier.

    Parameters
    ----------
    obligation_name : str
        Case-insensitive obligation type label (e.g. "purchase obligations").

    Returns
    -------
    Optional[int]
        Integer ID or *None* if the name is unknown.
    """
    sql = "SELECT id FROM obligation_types WHERE lower(name) = lower(?)"
    with _get_connection() as conn:
        row = conn.execute(sql, (obligation_name,)).fetchone()
    return row[0] if row else None


def get_period_amount(obligation_id: int, period_label: str) -> Optional[int]:
    """Return the *amount* attached to a (obligation_id, period) pair.

    Parameters
    ----------
    obligation_id : int
        Primary-key value from *obligation_types*.
    period_label  : str
        One of "total", "<1yr", "1-3yr", "3-5yr", or ">5yr" (case-insensitive).

    Returns
    -------
    Optional[int]
        Amount in whole US dollars or *None* if the pair does not exist.
    """
    sql = """
        SELECT amount_usd
          FROM commitment_amounts
         WHERE obligation_type_id = ? AND lower(period) = lower(?)
    """
    with _get_connection() as conn:
        row = conn.execute(sql, (obligation_id, period_label)).fetchone()
    return row[0] if row else None


def list_all_period_labels() -> List[str]:
    """Return the distinct set of period labels used in the table."""
    sql = "SELECT DISTINCT period FROM commitment_amounts ORDER BY period"
    with _get_connection() as conn:
        periods = [row[0] for row in conn.execute(sql)]
    return periods


# ---------------------------------------------------------------------------
# Convenience aggregators (one extra hop, not strictly required by the task)
# ---------------------------------------------------------------------------

def sum_all_non_total_periods(obligation_id: int) -> int:
    """Aggregate the amount across *all* periods *except* the 'total' row.

    This can be used as an integrity check by the agent – in the synthetic data
    generator the 'total' equals the sum of the four sub-periods.
    """
    sql = """
        SELECT SUM(amount_usd)
          FROM commitment_amounts
         WHERE obligation_type_id = ? AND period <> 'total'
    """
    with _get_connection() as conn:
        (val,) = conn.execute(sql, (obligation_id,)).fetchone()
    return val or 0


# ---------------------------------------------------------------------------
# Distractor / curiosity helpers (completely irrelevant to the question)
# ---------------------------------------------------------------------------

def get_company_meta(key: str) -> Optional[str]:
    """Fetch a value from the *company_meta* table (noise)."""
    sql = "SELECT value FROM company_meta WHERE key = ?"
    with _get_connection() as conn:
        row = conn.execute(sql, (key,)).fetchone()
    return row[0] if row else None


def get_random_exchange_rate(base_currency: str = "USD", quote_currency: str = "EUR") -> float:
    """Return a made-up FX rate – a pure red herring for the agent."""
    import random, time

    random.seed(hash((base_currency, quote_currency, int(time.time() // 3600))))
    # Anchored around ~0.9-1.2 range for USD/EUR just for plausibility.
    return round(random.uniform(0.9, 1.2), 4)


# Re-export what should be visible to `import *`
__all__ = [
    "list_all_obligation_type_names",
    "get_obligation_type_id",
    "get_period_amount",
    "list_all_period_labels",
    "sum_all_non_total_periods",
    "get_company_meta",
    "get_random_exchange_rate",
]