"""tools_augmented.py

Augmented toolset exposing *higher-level* accessors on top of the
`synthetic_finance.db` database created by
*synthetic_db_generator_augmented.py*.

An analyst (or autonomous agent) must chain several tools to surface the
numbers needed to answer the question about the year-over-year change in
rental expenses:

1. `fetch_company_id`                       – resolve an internal `company_id`  
2. `fetch_annual_rental_expense`            – pull the FY-2019 base (millions)  
3. `fetch_future_split_commitments`         – obtain the FY-2020 per-type rows
4. `aggregate_commitments_thousands`        – sum the split rows (thousands)    
5. `convert_thousands_to_millions`          – normalise to millions             
6. `calculate_percentage_change`            – compute the YoY % delta           

Several *distractor* helpers are also exposed – they surface information that
is **not** required to solve the task but could lure naïve agents into
unproductive branches.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Union

_DB_PATH = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _open_conn():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected sqlite database not found at '{_DB_PATH}'. Make sure to run the \
            synthetic_db_generator_augmented.py script first."
        )
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Core tools (needed for the *optimal* solution path)
# ---------------------------------------------------------------------------

def fetch_company_id(company_name: str) -> int:
    """Return the `company_id` for *company_name* or raise if it doesn't exist."""
    with _open_conn() as conn:
        cur = conn.execute("SELECT company_id FROM companies WHERE company_name = ?", (company_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company '{company_name}' not found in DB.")
    return int(row[0])


def fetch_annual_rental_expense(company_id: int, fiscal_year: int) -> float:
    """Retrieve *annual* rental expense (millions USD)."""
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT expense_millions
            FROM   rental_expenses
            WHERE  company_id = ? AND fiscal_year = ?
            """,
            (company_id, fiscal_year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No annual rental expense found for company_id={company_id}, FY={fiscal_year}.")
    return float(row[0])


def fetch_future_split_commitments(company_id: int, fiscal_year: int) -> List[Tuple[str, int]]:
    """Return a list of `(lease_type, amount_thousands)` for the given *company* / *year*."""
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT lease_type, amount_thousands
            FROM   future_minimum_payments_split
            WHERE  company_id = ? AND fiscal_year = ?
            """,
            (company_id, fiscal_year),
        )
        rows = cur.fetchall()
    if not rows:
        raise ValueError(
            f"No split commitment rows for company_id={company_id}, FY={fiscal_year}."
        )
    # Each row: (lease_type, amount_thousands)
    return [(str(r[0]), int(r[1])) for r in rows]


def aggregate_commitments_thousands(rows: List[Tuple[str, int]]) -> int:
    """Sum the `amount_thousands` column of *rows*.  Returns an **int** in thousands."""
    return sum(amount for _lease_type, amount in rows)


def convert_thousands_to_millions(amount_thousands: Union[int, float]) -> float:
    """Utility: convert from thousands of USD to millions of USD."""
    return float(amount_thousands) / 1_000.0


def calculate_percentage_change(base: float, new: float) -> float:
    """Return the percentage change from *base* to *new* (increase positive)."""
    return (new - base) / base * 100.0


# ---------------------------------------------------------------------------
# Distractor / auxiliary tools (not required for the shortest path)
# ---------------------------------------------------------------------------

def fetch_quarterly_rental_expenses(company_id: int, fiscal_year: int) -> Dict[int, float]:
    """Return a mapping `quarter -> expense_millions` for a specific fiscal year."""
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT fiscal_quarter, expense_millions
            FROM   rental_expense_quarterly
            WHERE  company_id = ? AND fiscal_year = ?
            ORDER BY fiscal_quarter
            """,
            (company_id, fiscal_year),
        )
        rows = cur.fetchall()
    return {int(qtr): float(val) for qtr, val in rows}


def fetch_vehicle_lease_commitment(company_id: int, fiscal_year: int) -> int:
    """Return only the *vehicle* lease commitment (thousands USD).

    Included solely as a potential decoy – *not* sufficient to answer
    the headline question."""
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT amount_thousands
            FROM   future_minimum_payments_split
            WHERE  company_id = ? AND fiscal_year = ? AND lease_type = 'vehicles'
            """,
            (company_id, fiscal_year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("No vehicle lease commitment found.")
    return int(row[0])


__all__ = [
    # Core path
    "fetch_company_id",
    "fetch_annual_rental_expense",
    "fetch_future_split_commitments",
    "aggregate_commitments_thousands",
    "convert_thousands_to_millions",
    "calculate_percentage_change",
    # Distractors
    "fetch_quarterly_rental_expenses",
    "fetch_vehicle_lease_commitment",
]