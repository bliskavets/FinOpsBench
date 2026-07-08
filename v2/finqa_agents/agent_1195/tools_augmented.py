"""
Augmented tool-set for the synthetic finance environment
========================================================
These helpers sit *on top of* the richer, augmented SQLite database created by
`synthetic_db_generator_augmented.py`.  No direct SQL access is exposed to the
agent; instead, it can call the well-defined functions below.

The design purposefully introduces a few distracting utilities that are **not**
needed to solve the target question so that an uninformed agent can waste
calls on them.  The shortest successful path, however, relies on chaining the
following core tools:

1. list_loc_categories()                – discover available LOC categories.
2. get_years_for_category(category, …)  – inspect which years have data.
3. get_loc_secured_percentage(category, year) – obtain the actual percentages.
4. calculate_average(numbers)           – compute the arithmetic mean.

Internally the code uses a *read-only* SQLite connection opened via the URI
scheme `file:<path>?mode=ro`.  The database file location can be overridden by
setting the environment variable `FINANCE_DB_PATH`; otherwise it defaults to
`synthetic_finance.db` in the CWD.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List

###############################################################################
# Internal helpers                                                            #
###############################################################################

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _connect() -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* SQLite connection or raise if DB missing."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Expected SQLite database at '{_DB_PATH}'. "
            "Did you generate it via synthetic_db_generator_augmented.py?"
        )

    # `uri=True` allows the mode=ro flag which makes the DB read-only – safer.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)

###############################################################################
# Core tools – directly useful for the target task                            #
###############################################################################


def list_loc_categories() -> List[str]:
    """Return all LOC (letter-of-credit) category *names* present in the DB.

    Example output: ["standby", "commercial", "revolving"]
    The agent has to pick the relevant one ("standby") for the task.
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM loc_categories ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_years_for_category(category_name: str, *, ascending: bool = False) -> List[int]:
    """Return the list of fiscal years for which *category_name* has data.

    Parameters
    ----------
    category_name : str
        Name of the LOC category (case-insensitive).
    ascending : bool, default False
        Whether to sort the years ASC or DESC.
    """
    order = "ASC" if ascending else "DESC"
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ls.fiscal_year
            FROM   loc_security AS ls
            JOIN   loc_categories AS c ON c.id = ls.category_id
            WHERE  LOWER(c.name) = LOWER(?)
            ORDER  BY ls.fiscal_year {order};
            """.format(order=order),
            (category_name,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_loc_secured_percentage(category_name: str, year: int) -> int:
    """Return the *secured-percentage* for a given LOC *category* and *year*.

    Raises ValueError if the combination does not exist.
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ls.secured_percentage
            FROM   loc_security AS ls
            JOIN   loc_categories AS c ON c.id = ls.category_id
            WHERE  LOWER(c.name) = LOWER(?) AND ls.fiscal_year = ?;
            """,
            (category_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No secured-percentage found for category '{category_name}' in {year}."
            )
        return row[0]
    finally:
        conn.close()


def calculate_average(numbers: List[float]) -> float:
    """Return the arithmetic mean of *numbers*.

    Provided as a separate tool so an agent can choose either to do the maths
    itself or to off-load it here.
    """
    if not numbers:
        raise ValueError("Cannot compute average of an empty list.")
    return sum(numbers) / len(numbers)

###############################################################################
# Distractor tools – *not* needed for the target question                      #
###############################################################################


def get_commitment_types() -> List[str]:
    """Return available commitment types (purely informative, distractor)."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM commitment_types ORDER BY name ASC;")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_commitment_amount(year: int, commitment_type_name: str) -> float:
    """Return the commitment *amount* (in millions) for the specified record.

    This tool is included to enlarge the action space and is *irrelevant* to
    the standby-LOC security question.
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT cm.amount_mn
            FROM   commitments AS cm
            JOIN   commitment_types AS ct ON ct.id = cm.commitment_type_id
            WHERE  cm.fiscal_year = ? AND LOWER(ct.name) = LOWER(?);
            """,
            (year, commitment_type_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No commitment data for '{commitment_type_name}' in {year}."
            )
        return row[0]
    finally:
        conn.close()
