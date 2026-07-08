"""
Tools – Augmented Edition
=========================
A richer toolkit that sits *on top* of the augmented database produced by
`synthetic_db_generator_augmented.py`.  Multiple overlapping abstractions are
exposed so that an agent may reach the final answer through several alternative
routes (multi-hop reasoning), while also providing distracting utilities that
are not required for the real task.

Every public function below is **intended** to be callable by an LLM-style
agent.  All helpers prefixed with an underscore are internal and must **not**
be referenced directly by the agent (they will not appear in the tool
specification that the evaluation harness builds).
"""

import sqlite3
from typing import List, Tuple
import random
import pathlib

# ---------------------------------------------------------------------------
# Global configuration
# ---------------------------------------------------------------------------
DB_PATH = pathlib.Path("synthetic_finance.db").as_posix()

# ---------------------------------------------------------------------------
# Internal helpers  (not exposed as tools)
# ---------------------------------------------------------------------------

def _connect():
    """Return a *new* SQLite connection to the augmented DB."""
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: Tuple) -> tuple:
    """Utility: execute SELECT that must return exactly one row."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()
    if row is None:
        raise ValueError("No record found for query: %s params=%s" % (query, params))
    return row


# ---------------------------------------------------------------------------
# TOOLS – Core primitives that an agent *should* stitch together
# ---------------------------------------------------------------------------

def list_balance_sheet_items() -> List[str]:
    """Return a list of *all* balance-sheet item names available in the DB."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM balance_sheet_items ORDER BY name;")
        items = [row[0] for row in cur.fetchall()]
    finally:
        conn.close()
    return items


def get_balance_sheet_item_id(item_name: str) -> int:
    """Given an item name, return its internal numeric identifier."""
    row = _fetch_one(
        "SELECT item_id FROM balance_sheet_items WHERE name = ?;", (item_name,)
    )
    return int(row[0])


def get_fiscal_year_id(year: int) -> int:
    """Translate a calendar year (e.g., 2013) into the surrogate key year_id."""
    row = _fetch_one("SELECT year_id FROM fiscal_years WHERE year = ?;", (year,))
    return int(row[0])


def get_amount_by_ids(year_id: int, item_id: int) -> float:
    """Return the stored amount (in millions USD) for a (year_id, item_id) pair."""
    row = _fetch_one(
        """
        SELECT amount
        FROM   balance_sheet_values
        WHERE  year_id = ? AND item_id = ?;
        """,
        (year_id, item_id),
    )
    return float(row[0])


def get_balance(item_name: str, year: int) -> float:
    """Convenience wrapper that combines the three primitive steps above."""
    item_id = get_balance_sheet_item_id(item_name)
    year_id = get_fiscal_year_id(year)
    return get_amount_by_ids(year_id, item_id)


# ---------------------------------------------------------------------------
# TOOLS – Financial utilities (needed for the MAIN question)
# ---------------------------------------------------------------------------

def calculate_percentage_change(current_value: float, previous_value: float) -> float:
    """Generic percentage-change utility.  Keeps the sign for declines."""
    if previous_value == 0:
        raise ZeroDivisionError("previous_value is zero; cannot compute change")
    return (current_value - previous_value) / previous_value * 100.0


def format_as_percentage(value: float, decimals: int = 1) -> str:
    """Render a numeric percentage as a human-readable string (e.g., -36.6%)."""
    return f"{value:.{decimals}f}%"


# ---------------------------------------------------------------------------
# TOOLS – Distractors & supplementary analytics (NOT needed for the answer)
# ---------------------------------------------------------------------------

def get_total_debt(year: int) -> float:
    """Return the *total debt* amount for a given year (irrelevant to the task)."""
    return get_balance("total_debt", year)


def calculate_debt_to_cash_ratio(year: int) -> float:
    """Compute Total Debt / Cash ratio for a year (distractor metric)."""
    debt = get_total_debt(year)
    cash = get_balance("cash_cash_equivalents_and_marketable_securities", year)
    if cash == 0:
        return float("inf")
    return debt / cash


def get_random_financial_quote() -> str:
    """Return a random, motivational finance-related quote (pure distraction)."""
    quotes = [
        "Price is what you pay; value is what you get.",
        "In investing, what is comfortable is rarely profitable.",
        "Know what you own, and know why you own it.",
        "Risk comes from not knowing what you're doing.",
    ]
    return random.choice(quotes)
