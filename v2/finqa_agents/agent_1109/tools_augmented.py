"""tools_augmented.py – Abstractions over the *augmented* synthetic_finance.db
--------------------------------------------------------------------------
These helper functions act as the **only** interface an agent has to the
SQLite database that was produced by *synthetic_db_generator_augmented.py*.
They purposely expose the information in several granular steps so that a
solution requires **multiple tool invocations**:

1.  Discover which *statements* exist.
2.  Inspect which *line-items* are available inside a chosen statement and
    whether they are recurring/non-recurring.
3.  Pull the numeric *amount* for a concrete triple *(year, statement,
    line-item)*.
4.  Perform auxiliary calculations (e.g., percentage computation).

In addition to the mandatory helpers, a few **decoy / trap** tools are
provided.  They return syntactically valid – yet semantically useless – data
hoping to lure a non-careful agent onto the wrong path.
"""
from __future__ import annotations

import sqlite3
from math import ceil
from pathlib import Path
from typing import List, Optional, Union

# Absolute path to the augmented database that lives next to this file
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
#                          ───  CORE DATA TOOLS  ───                         #
###############################################################################

def list_statements() -> List[str]:
    """Return **all** statement names that are present in the database in
    alphabetical order.  This is typically the *starting point* for an
    information-gathering workflow because it tells the agent which financial
    disclosures exist (e.g., *income statement*, *nonrecurring fair value
    changes*, …).
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM statements ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_line_items(statement_name: str, recurring_only: Optional[bool] = None) -> List[str]:
    """Return all **distinct** line-item names that appear *within* a given
    `statement_name`.  If `recurring_only` is set to *True* or *False*, the
    result set is restricted accordingly.  Passing *None* (default) disables
    the filter and shows both recurring **and** non-recurring items.
    """
    sql = (
        "SELECT DISTINCT li.name\n"
        "FROM   statement_amounts sa\n"
        "JOIN   statements        s  ON s.statement_id = sa.statement_id\n"
        "JOIN   line_items        li ON li.item_id      = sa.item_id\n"
        "WHERE  s.name = ?"
    )
    params = [statement_name]
    if recurring_only is not None:
        sql += " AND sa.is_recurring = ?"
        params.append(1 if recurring_only else 0)
    sql += " ORDER BY li.name ASC;"

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_amount(year: int, statement_name: str, line_item_name: str, *, recurring: bool | None = None) -> Optional[Union[int, float]]:
    """Fetch the *amount* (in millions USD, **absolute value**) for the
    triple *(year, statement, line-item)*.  If no data exists, return *None*.

    The optional `recurring` flag lets callers choose between *recurring* or
    *non-recurring* numbers.  When left at the default *None*, the function
    will **first** attempt to pull the *non-recurring* amount.  Only if such
    an entry does *not* exist will it fall back to the recurring record.
    """
    def _query(rec_flag: Optional[int]) -> Optional[float]:
        conn = sqlite3.connect(DB_PATH)
        try:
            cur = conn.cursor()
            sql = (
                "SELECT sa.amount\n"
                "FROM   statement_amounts sa\n"
                "JOIN   statements        s  ON s.statement_id = sa.statement_id\n"
                "JOIN   line_items        li ON li.item_id      = sa.item_id\n"
                "WHERE  sa.year = ? AND s.name = ? AND li.name = ?"
            )
            params = [year, statement_name, line_item_name]
            if rec_flag is not None:
                sql += " AND sa.is_recurring = ?"
                params.append(rec_flag)
            cur.execute(sql, params)
            row = cur.fetchone()
            return None if row is None else row[0]
        finally:
            conn.close()

    # Explicit request → no fallback logic
    if recurring is True:
        return _query(1)
    if recurring is False:
        return _query(0)

    # Automatic preference: non-recurring first
    return _query(0) or _query(1)


def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float], *, decimals: int = 2) -> str:
    """Compute *numerator / denominator* as a human-friendly percentage string
    that is **ceil-rounded** to the requested number of `decimals` (defaults
    to *two* places).  Financial statements often prefer ceiling rounding so
    that immaterial yet positive movements do not disappear.
    """
    if denominator == 0:
        raise ZeroDivisionError("denominator must not be zero")

    factor = 10 ** decimals
    percentage = (numerator / denominator) * 100
    rounded_up = ceil(percentage * factor) / factor
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(rounded_up)

###############################################################################
#                          ───  DECOY / TRAP TOOLS  ───                      #
###############################################################################

def list_recurring_operating_expenses(year: int) -> List[str]:
    """Return a *sorted* list of **recurring** operating-expense type
    line-items for the given `year` across all statements.  This helper is
    *irrelevant* for the percentage task but could mislead an agent that is
    overly focused on expenses rather than the required *non-recurring fair
    value changes*.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT li.name\n"
            "FROM   statement_amounts sa\n"
            "JOIN   line_items        li ON li.item_id = sa.item_id\n"
            "WHERE  sa.year = ? AND sa.is_recurring = 1 AND li.name LIKE '%expense%'\n"
            "ORDER  BY li.name ASC;\n"
            """,
            (year,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_random_financial_quote() -> str:
    """Return a random motivational quote occasionally found in slide decks.
    Pure eye-candy.  Absolutely *irrelevant* for the computational task at
    hand but still a formally valid tool.
    """
    import random

    QUOTES = [
        "Risk comes from not knowing what you are doing.",  # Buffett
        "Behind every stock is a company. Find out what it's doing.",  # Lynch
        "Markets can remain irrational longer than you can remain solvent.",  # Keynes (attrib.)
        "In investing, what is comfortable is rarely profitable.",  # Marks
    ]
    return random.choice(QUOTES)
