"""tools_augmented.py

Augmented toolset for interacting with the *augmented* synthetic finance
SQLite database produced by `synthetic_db_generator_augmented.py`.

The guiding idea behind this module is to expose **small, single-purpose**
functions so that an agent must chain together several calls (multi-hop
reasoning) to obtain the numbers required to answer the question about
Advance Auto Parts’ 2015 allowance for doubtful accounts.

The module also purposefully includes **distracting/decoy** tools that work
on tables (e.g. *inventory_reserves*) which are irrelevant for the correct
answer, making the search space larger for an agentic model.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple, Union

# ---------------------------------------------------------------------------
# Internal helpers (NOT exported)
# ---------------------------------------------------------------------------
_DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")


def _ro_connection():
    """Return a *read-only* SQLite connection to the synthetic DB."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True, check_same_thread=False)


# ---------------------------------------------------------------------------
# Core high-level helpers that are **exported as tools**
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return a list with the names of all companies present in the DB."""
    with _ro_connection() as conn:
        cur = conn.execute("SELECT name FROM companies ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_company_id(company_name: str) -> int:
    """Translate *company_name* to its internal numeric `companies.id`.

    Raises a ValueError if the company cannot be found, enforcing that the
    agent must pass the exact name (case-insensitive lookup is supported).
    """
    with _ro_connection() as conn:
        cur = conn.execute(
            "SELECT id FROM companies WHERE LOWER(name)=LOWER(?) LIMIT 1;",
            (company_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown company '{company_name}'.")
        return int(row[0])


def list_fiscal_years(company_name: str) -> List[int]:
    """Return every fiscal year found for *company_name* (ascending order)."""
    company_id = get_company_id(company_name)
    with _ro_connection() as conn:
        cur = conn.execute(
            "SELECT fiscal_year FROM fiscal_periods WHERE company_id=? ORDER BY fiscal_year;",
            (company_id,),
        )
        return [int(row[0]) for row in cur.fetchall()]


def get_fiscal_period_id(company_name: str, fiscal_year: int) -> int:
    """Return the primary-key id for (*company_name*, *fiscal_year*)."""
    company_id = get_company_id(company_name)
    with _ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT id FROM fiscal_periods
            WHERE company_id=? AND fiscal_year=? LIMIT 1;
            """,
            (company_id, fiscal_year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Fiscal year {fiscal_year} for company '{company_name}' not found."
            )
        return int(row[0])


def fetch_allowance_balance(fiscal_period_id: int, stage: str) -> int:
    """Return the allowance balance for *fiscal_period_id* at a given *stage*.

    *stage* must be either "begin" or "end"; anything else raises.
    """
    stage = stage.lower()
    if stage not in {"begin", "end"}:
        raise ValueError("stage must be 'begin' or 'end'")

    with _ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount FROM allowance_balances
            WHERE fiscal_period_id=? AND stage=? LIMIT 1;
            """,
            (fiscal_period_id, stage),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No allowance balance for period {fiscal_period_id} (stage={stage})."
            )
        return int(row[0])


def calculate_percentage_change(old_value: Union[int, float], new_value: Union[int, float]) -> float:
    """Return percentage change from *old_value* to *new_value* (1 decimal)."""
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing pct change")
    return round((new_value - old_value) / old_value * 100, 1)

# ---------------------------------------------------------------------------
# Extra / decoy helper functions (increase search space for the agent)
# ---------------------------------------------------------------------------

def fetch_inventory_balance(fiscal_period_id: int, stage: str) -> int:
    """Return the (irrelevant) inventory reserve balance for a period/stage.

    NOTE: this data is *not* necessary for answering the target question but
    is provided to potentially distract overly greedy agents.
    """
    stage = stage.lower()
    if stage not in {"begin", "end"}:
        raise ValueError("stage must be 'begin' or 'end'")
    column = "begin_balance" if stage == "begin" else "end_balance"
    with _ro_connection() as conn:
        cur = conn.execute(
            f"SELECT {column} FROM inventory_reserves WHERE fiscal_period_id=? LIMIT 1;",
            (fiscal_period_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No inventory reserve data for that period.")
        return int(row[0])


def fetch_allowance_movements(fiscal_period_id: int) -> Tuple[int, int]:
    """Return (charges_expenses, deductions) for a given fiscal period.

    This function gives *partial* information; an agent still needs the
    beginning/ending balances to compute the percentage change.
    """
    with _ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT charges_expenses, deductions FROM allowance_movements
            WHERE fiscal_period_id=? LIMIT 1;
            """,
            (fiscal_period_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No movement data for that period.")
        return int(row[0]), int(row[1])


# ---------------------------------------------------------------------------
# Public interface declaration so that orchestration frameworks can discover
# available tools automatically.
# ---------------------------------------------------------------------------
__all__ = [
    "list_companies",
    "get_company_id",
    "list_fiscal_years",
    "get_fiscal_period_id",
    "fetch_allowance_balance",
    "calculate_percentage_change",
    # Decoys
    "fetch_inventory_balance",
    "fetch_allowance_movements",
]
