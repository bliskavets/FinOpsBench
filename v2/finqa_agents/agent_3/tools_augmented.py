"""
A richer set of helper functions ("tools") that operate on the *augmented* SQLite
schema produced by `synthetic_db_generator_augmented.py`.

The goal is two-fold:
1. Provide everything an agent **needs** to calculate the requested metric.
2. Offer a few extra capabilities that look useful but are in fact *distractors*.

The augmented database lives (by default) at `synthetic_database_augmented.db` and
contains the following tables:
    • categories(id, name, classification)
    • reports(id, report_date, fiscal_year, quarter)
    • balances(id, report_id, category_id, amount_million)

All monetary figures are stored in *millions* of U.S. dollars.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

DB_PATH = Path("synthetic_finance.db")


def _connect() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the augmented database."""
    # uri syntax ensures we never accidentally create an empty DB if the file
    # is missing – an OperationalError will be raised instead.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def _fetch_single_balance(category_name: str, report_date: str) -> float:
    """Return the numeric balance (in millions) for *category* on *date*.

    Parameters
    ----------
    category_name : str
        The textual name exactly as it appears in the `categories.name` column
        (e.g. "available-for-sale investments").
    report_date : str (ISO YYYY-MM-DD)
        The financial-statement date.
    """
    sql = """
        SELECT b.amount_million
        FROM   balances   AS b
        JOIN   categories AS c ON c.id   = b.category_id
        JOIN   reports    AS r ON r.id   = b.report_id
        WHERE  c.name      = ?
          AND  r.report_date = ?
    """
    with _connect() as conn:
        cur = conn.execute(sql, (category_name, report_date))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No balance found for category='{category_name}' on date='{report_date}'."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# Public tools that *might* be useful to an autonomous agent
# ---------------------------------------------------------------------------

def get_balance_for_category_on_date(category_name: str, date_iso: str) -> float:
    """Return the balance (in millions) for *category_name* on *date_iso*."""
    return _fetch_single_balance(category_name, date_iso)


def get_total_cash_and_investments(date_iso: str) -> float:
    """Convenience wrapper for the frequently-used headline figure."""
    return _fetch_single_balance("total cash and investments", date_iso)


def list_categories_by_classification(classification: str = "asset") -> List[str]:
    """Return all category names that belong to *classification* (e.g. "asset")."""
    sql = "SELECT name FROM categories WHERE classification = ? ORDER BY name;"
    with _connect() as conn:
        cur = conn.execute(sql, (classification,))
        names = [row[0] for row in cur.fetchall()]
    return names


def get_report_metadata(date_iso: str) -> Tuple[int, int]:
    """Return (fiscal_year, quarter) for the given statement date.

    This function is *not* necessary for the final answer but may look useful
    to a model that is exploring the database.
    """
    sql = "SELECT fiscal_year, quarter FROM reports WHERE report_date = ?;"
    with _connect() as conn:
        cur = conn.execute(sql, (date_iso,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown report date '{date_iso}'.")
    return int(row[0]), int(row[1])


def calculate_percentage(part: Union[int, float], whole: Union[int, float], *, round_to_int: bool = True) -> str:
    """Return a formatted percentage string for *part/whole* × 100.

    Example
    -------
    >>> calculate_percentage(14001, 26302)
    '53%'
    """
    if whole == 0:
        raise ValueError("Cannot compute percentage with denominator 0.")
    pct = part / whole * 100
    pct = round(pct) if round_to_int else pct
    return f"{int(pct) if pct == int(pct) else round(pct, 2)}%"


# ---------------------------------------------------------------------------
# Distractor utilities (not required for the correct answer)
# ---------------------------------------------------------------------------

def sum_balances_for_classification(date_iso: str, classification: str = "asset") -> float:
    """Aggregate all balances for a given *classification* on *date_iso*."""
    sql = """
        SELECT SUM(b.amount_million)
        FROM   balances   AS b
        JOIN   categories AS c ON c.id = b.category_id
        JOIN   reports    AS r ON r.id = b.report_id
        WHERE  r.report_date = ?
          AND  c.classification = ?;
    """
    with _connect() as conn:
        cur = conn.execute(sql, (date_iso, classification))
        val = cur.fetchone()[0]
    return float(val)


def get_balance_growth(category_name: str, start_date: str, end_date: str) -> str:
    """Return the percentage growth between two dates for the specified category.

    This can lure an unwary agent into unnecessary extra calculations.
    """
    start_val = _fetch_single_balance(category_name, start_date)
    end_val = _fetch_single_balance(category_name, end_date)
    return calculate_percentage(end_val - start_val, start_val, round_to_int=False)


__all__ = [
    # Core tools essential for the correct plan
    "get_balance_for_category_on_date",
    "get_total_cash_and_investments",
    "calculate_percentage",
    # Supplementary / distractor helpers
    "list_categories_by_classification",
    "get_report_metadata",
    "sum_balances_for_classification",
    "get_balance_growth",
]
