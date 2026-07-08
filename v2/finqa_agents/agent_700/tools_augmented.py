"""tools_augmented.py
======================
A richer, more granular tool-kit that works on top of the *augmented* synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

Key characteristics
-------------------
1.  **Multi-hop path to the answer** – no single tool delivers the final
    figure; an agent must chain several utilities:
        • map a *plain-English* category → internal code
        • fetch four quarterly rows for each year
        • aggregate them
        • perform a unit conversion (thousand → million)
        • finally compute the percentage change
2.  **Distractor tools** – a couple of helpers expose unrelated data to create
    potential dead-ends.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Union

# Default path to the SQLite DB.  Tests & orchestrating scripts are expected to
# either generate the DB in the CWD or patch this constant via env / monkeypatch.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# 1️⃣  Lookup & retrieval helpers (DB access abstractions)
# ---------------------------------------------------------------------------

def lookup_category_code(description: str, db_path: str = DB_PATH) -> str:
    """Translate a human-readable *description* into its compact category code.

    Parameters
    ----------
    description : str
        e.g. "continuing_operations", "discontinued_operations".

    Returns
    -------
    str
        The category_code (e.g. "CO").
    """
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT category_code
            FROM expense_categories
            WHERE description = ?;
            """,
            (description,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No category_code found for description '{description}'.")
        return row[0]
    finally:
        conn.close()


def fetch_quarterly_interest_expense(year: int, category_code: str, *, db_path: str = DB_PATH) -> List[float]:
    """Return the four quarterly interest-expense numbers (in *thousands* USD).

    The list is sorted by quarter (Q1..Q4). If any quarter is missing the
    function raises an error so the caller can handle incomplete data.
    """
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT quarter, amount_thousand
            FROM interest_expense_quarterly
            WHERE year = ? AND category_code = ?
            ORDER BY quarter ASC;
            """,
            (year, category_code),
        )
        rows = cur.fetchall()
        if len(rows) != 4:
            raise ValueError(
                f"Expected 4 quarterly rows for year {year}, category {category_code}; got {len(rows)}."
            )
        # rows is List[Tuple[int, float]] – ensure Q1..Q4 contiguous
        amounts = [amt for (_q, amt) in rows]
        return amounts
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# 2️⃣  Numeric helpers (no DB access)
# ---------------------------------------------------------------------------

def sum_amounts_thousand(amounts: List[float]) -> float:
    """Aggregate a list of figures (all in *thousands* USD)."""
    return float(sum(amounts))


def convert_thousand_to_million(amount_thousand: Union[int, float]) -> float:
    """Convert a value expressed in *thousands* of USD to *millions* of USD."""
    return float(amount_thousand) / 1_000.0


def compute_percent_increase(old_value: Union[int, float], new_value: Union[int, float]) -> float:
    """Standard percent-increase formula: (new - old) / old * 100"""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percent increase from 0.")
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# 3️⃣  Distractor helpers (irrelevant but plausible)
# ---------------------------------------------------------------------------

def get_random_operating_expense_sample(year: int, quarter: int, db_path: str = DB_PATH) -> float:
    """Return operating expenses (category 'OE') for *one* quarter.

    Purely a distractor – not needed to answer the main question.
    """
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_thousand
            FROM interest_expense_quarterly
            WHERE year = ? AND quarter = ? AND category_code = 'OE';
            """,
            (year, quarter),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No operating expense data for the specified period.")
        return float(row[0])
    finally:
        conn.close()


def list_available_categories(db_path: str = DB_PATH) -> List[Tuple[str, str]]:
    """Return a list of (category_code, description) pairs present in the DB.

    Another distractor exposing meta-information.  Could be used by sophisticated
    agents but is not required for the golden path.
    """
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT category_code, description FROM expense_categories ORDER BY category_code;")
        return cur.fetchall()
    finally:
        conn.close()
