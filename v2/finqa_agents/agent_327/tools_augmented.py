"""tools_augmented.py
----------------------
Higher-level helper functions ("tools") that a language-model agent can call
when reasoning over the *augmented* synthetic finance database created by
`synthetic_db_generator_augmented.py`.

The tools purposefully expose *just enough* information to recover the answer
while encouraging multi-hop reasoning.  Several distracting / irrelevant tools
are also provided so that an agent must choose its path wisely.
"""

import sqlite3
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"  # Expected location of the SQLite file


# ---------------------------------------------------------------------------
# Internal helpers (not exposed via __all__)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a read-only sqlite3 connection to the database."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    with _get_connection() as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: Tuple = ()) -> Tuple:
    with _get_connection() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no results. SQL: %s Params: %s" % (query, params))
        return row


# ---------------------------------------------------------------------------
# PUBLIC TOOL FUNCTIONS
# ---------------------------------------------------------------------------

# 1) Discoverability helpers -------------------------------------------------

def list_available_fiscal_years() -> List[int]:
    """Return every fiscal year present in the opening balance table."""
    rows = _fetchall("SELECT fiscal_year FROM opening_unrecognized_tax_benefits ORDER BY fiscal_year")
    return [r[0] for r in rows]


# 2) Core data retrieval tools ----------------------------------------------

def get_opening_unrecognized_tax_benefit_balance(fiscal_year: int) -> int:
    """Opening balance (in thousands) for *fiscal_year*."""
    row = _fetchone(
        "SELECT opening_balance_k$ FROM opening_unrecognized_tax_benefits WHERE fiscal_year = ?",
        (fiscal_year,),
    )
    return row[0]


def list_unrecognized_tax_benefit_events(
    fiscal_year: int, *, include_zero_impact: bool = False
) -> List[Tuple[str, int]]:
    """Return [(event_type, change_k$), ...] for the given *fiscal_year*.

    Parameters
    ----------
    include_zero_impact : bool, default False
        If False (default) rows where `change_k$ = 0` are filtered out so the
        caller only receives events that actually move the balance.
    """
    if include_zero_impact:
        rows = _fetchall(
            "SELECT event_type, change_k$ FROM unrecognized_tax_benefit_events WHERE fiscal_year = ?",
            (fiscal_year,),
        )
    else:
        rows = _fetchall(
            "SELECT event_type, change_k$ FROM unrecognized_tax_benefit_events WHERE fiscal_year = ? AND change_k$ <> 0",
            (fiscal_year,),
        )
    return [(r[0], r[1]) for r in rows]


def get_total_unrecognized_tax_benefit_change(fiscal_year: int) -> int:
    """Net change (Σ change_k$) for unrecognized tax benefits in *fiscal_year*."""
    row = _fetchone(
        "SELECT COALESCE(SUM(change_k$), 0) FROM unrecognized_tax_benefit_events WHERE fiscal_year = ?",
        (fiscal_year,),
    )
    return row[0]


def compute_ending_unrecognized_tax_benefit_balance(fiscal_year: int) -> int:
    """Convenience helper: opening balance + net change."""
    opening = get_opening_unrecognized_tax_benefit_balance(fiscal_year)
    delta = get_total_unrecognized_tax_benefit_change(fiscal_year)
    return opening + delta


# 3) Basic math utilities ----------------------------------------------------

def sum_numbers(numbers: List[int]) -> int:
    """Return the arithmetic sum of a list of integers."""
    return sum(numbers)


def calculate_percentage_change(start_amount: int, end_amount: int, decimals: int = 1) -> float:
    """Compute % change from *start_amount* to *end_amount*, rounded."""
    if start_amount == 0:
        raise ZeroDivisionError("start_amount cannot be zero")
    pct = (end_amount - start_amount) / start_amount * 100
    return round(pct, decimals)


# 4) Distractor / decoy tools ------------------------------------------------

def get_pension_expense(fiscal_year: int) -> int:
    """Return pension expense (in thousands) – NOT NEEDED FOR THE TASK."""
    row = _fetchone(
        "SELECT expense_k$ FROM pension_expense WHERE fiscal_year = ?",
        (fiscal_year,),
    )
    return row[0]


def get_interest_and_penalties(fiscal_year: int) -> Tuple[int, int]:
    """Return (interest_k$, penalties_k$) – IRRELEVANT TO THE TASK."""
    row = _fetchone(
        "SELECT interest_k$, penalties_k$ FROM penalties_interest WHERE fiscal_year = ?",
        (fiscal_year,),
    )
    return row[0], row[1]


# ---------------------------------------------------------------------------
# Re-export list – what the agent sees when it does `from tools_augmented import *`
# ---------------------------------------------------------------------------
__all__ = [
    # Discoverability
    "list_available_fiscal_years",
    # Core data retrieval
    "get_opening_unrecognized_tax_benefit_balance",
    "list_unrecognized_tax_benefit_events",
    "get_total_unrecognized_tax_benefit_change",
    "compute_ending_unrecognized_tax_benefit_balance",
    # Math utilities
    "sum_numbers",
    "calculate_percentage_change",
    # Distractors
    "get_pension_expense",
    "get_interest_and_penalties",
]