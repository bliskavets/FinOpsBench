""" 
Higher-level helper tools that sit on top of the *augmented* synthetic finance
SQLite database.  These are the ONLY entry-points that an agent will be able to
invoke directly.  All of them are intentionally designed to be small,
human-readable, single-purpose utilities that reveal only the pieces of data
an agent might reasonably need in finance-oriented analytical tasks.

The correct answer for the running example (percentage change in R&D expense
from 2015 to 2016) can be derived by combining two or more of the tools below.
Several additional, distracting tools are also provided; they surface data that
are irrelevant for the current question but could be useful for other, more
complex tasks.
"""

import sqlite3
from typing import List, Tuple, Optional

_DB_PATH = "synthetic_finance.db"  # The database file created by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helpers – NOT visible to the agent.
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


# ---------------------------------------------------------------------------
# Public tools (agent-visible) – these are exported at the bottom of the file.
# ---------------------------------------------------------------------------

def list_financial_items() -> List[str]:
    """Return a sorted list of *all* financial item names that exist in the
    database (e.g. "Revenue", "R&D Expense", "Net Income", …)."""
    rows = _fetchall("SELECT name FROM financial_items ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_item_id(item_name: str) -> int:
    """Return the internal numeric ID for a financial item.  Raises a ValueError
    if the item does not exist.  This indirection encourages multi-hop plans
    where the agent must first map the human-friendly name to an ID before it
    can obtain yearly figures via other tools.
    """
    row = _fetchone(
        "SELECT item_id FROM financial_items WHERE name = ?;",
        (item_name,),
    )
    if row is None:
        raise ValueError(f"Financial item '{item_name}' not found in the database.")
    return int(row[0])


def list_years_for_item(item_name: str) -> List[int]:
    """Return an ordered list of fiscal years for which *item_name* is available.
    Example:
        >>> list_years_for_item("R&D Expense")
        [2014, 2015, 2016, 2017, 2018]
    """
    item_id = get_item_id(item_name)
    rows = _fetchall(
        "SELECT year FROM yearly_financial_data WHERE item_id = ? ORDER BY year ASC;",
        (item_id,),
    )
    return [int(r[0]) for r in rows]


def get_financial_amount(item_name: str, year: int, *, currency: str = "USD") -> float:
    """Return the *amount_million* for the specified *item_name* and *year*.

    The amount is returned in millions of *currency*.  For now, all amounts are
    stored in USD, so any currency other than "USD" results in a ValueError.
    This artificial constraint plants the seed for future tasks involving
    currency conversion.
    """
    if currency != "USD":
        raise ValueError("Currency conversion not supported in this simplified tool.")
    item_id = get_item_id(item_name)
    row = _fetchone(
        """
        SELECT amount_million FROM yearly_financial_data
        WHERE item_id = ? AND year = ?;
        """,
        (item_id, year),
    )
    if row is None:
        raise ValueError(
            f"No data for financial item '{item_name}' in fiscal year {year}."
        )
    return float(row[0])


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value* using the common
    formula ((new – old) / old) * 100.  A negative result denotes a decrease."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change because old_value is zero.")
    return (new_value - old_value) / old_value * 100.0


# ---------------------------------------------------------------------------
# Red-herring / supplementary tools – they have nothing to do with the
# immediate task but simulate a richer corporate finance toolkit.
# ---------------------------------------------------------------------------

def list_rd_departments() -> List[str]:
    """Return all R&D department names (e.g. "Chemistry R&D")."""
    rows = _fetchall("SELECT dept_name FROM rd_departments ORDER BY dept_name ASC;")
    return [r[0] for r in rows]


def get_rd_department_expense(dept_name: str, year: int) -> float:
    """Return the R&D *department-level* expense for a given *dept_name* and *year*
    in millions USD."""
    row = _fetchone(
        """
        SELECT e.amount_million
        FROM rd_department_expense e
        JOIN rd_departments d ON d.dept_id = e.dept_id
        WHERE d.dept_name = ? AND e.year = ?;
        """,
        (dept_name, year),
    )
    if row is None:
        raise ValueError(
            f"No department-level R&D data for '{dept_name}' in {year}.")
    return float(row[0])


def total_rd_expense_via_departments(year: int) -> float:
    """Return the *total* R&D expense for *year* by summing up all department
    entries.  This provides an alternate (more convoluted) path to obtain the
    same company-wide figure.
    """
    rows = _fetchall(
        "SELECT amount_million FROM rd_department_expense WHERE year = ?;",
        (year,),
    )
    if not rows:
        raise ValueError(f"No R&D department data for year {year}.")
    return round(sum(r[0] for r in rows), 2)


def get_exchange_rate(date: str, from_currency: str, to_currency: str) -> float:
    """Return the exchange *rate* for a given ISO currency pair on *date*.
    Mostly irrelevant for the current QA but can be used for more advanced
    currency-conversion tasks an agent might encounter.
    """
    row = _fetchone(
        """
        SELECT rate FROM exchange_rates
        WHERE date = ? AND from_currency = ? AND to_currency = ?;
        """,
        (date, from_currency, to_currency),
    )
    if row is None:
        raise ValueError("Requested exchange rate not found.")
    return float(row[0])


# ---------------------------------------------------------------------------
# Explicit export list – this controls what *from tools_augmented import *"
# will expose to an agent.
# ---------------------------------------------------------------------------
__all__ = [
    # Core tools needed for the correct plan
    "list_financial_items",
    "get_item_id",
    "list_years_for_item",
    "get_financial_amount",
    "calculate_percentage_change",
    # Distractors / supplementary tools
    "list_rd_departments",
    "get_rd_department_expense",
    "total_rd_expense_via_departments",
    "get_exchange_rate",
]