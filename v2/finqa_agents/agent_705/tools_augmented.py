import sqlite3
from pathlib import Path
from typing import List, Union, Tuple, Optional

"""tools_augmented.py

A higher-level, read-only API on top of the *augmented* synthetic_finance.db.
Calling code must compose several of the utilities below to ultimately
retrieve the information needed to answer the question.

The schema produced by synthetic_db_generator_augmented.py is intentionally
more granular:
    securities(id, security_name, category)
    fair_value_yearly(security_id, fiscal_year, fair_value_millions)
    security_attributes(security_id, attribute, value)

Tools implemented here purposely reveal only small slices of data so that an
agent has to chain multiple calls (≥2 hops) to reach the final answer.
"""

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers
###############################################################################

def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* connection to the SQLite DB.

    Opening through the immutable URI ensures the DB cannot be modified from
    the tool layer nor by an LLM-powered agent.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "synthetic_finance.db not found – run synthetic_db_generator_augmented.py first."
        )
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?immutable=1", uri=True)

###############################################################################
# Public tools – available to the agent
###############################################################################

def list_all_security_names() -> List[str]:
    """Return every security present in the master table, alphabetically sorted."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT security_name FROM securities ORDER BY security_name ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_security_names_by_category(category: str) -> List[str]:
    """Return the names of all securities belonging to a given category (case-insensitive)."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT security_name FROM securities
            WHERE LOWER(category) = LOWER(?)
            ORDER BY security_name;
            """,
            (category,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_security_id(security_name: str) -> int:
    """Return the internal numeric id for a security name.

    Raises
    ------
    ValueError if the security cannot be found.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM securities WHERE security_name = ?;",
            (security_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Security '{security_name}' not found in the database.")
        return int(row[0])
    finally:
        conn.close()


def list_available_years_for_security(security_name: str) -> List[int]:
    """Return the fiscal years for which a given security has fair-value entries."""
    sec_id = get_security_id(security_name)
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT fiscal_year FROM fair_value_yearly
            WHERE security_id = ? ORDER BY fiscal_year;
            """,
            (sec_id,),
        )
        return [int(row[0]) for row in cur.fetchall()]
    finally:
        conn.close()


def get_fair_value_by_security_id_and_year(security_id: int, year: Union[int, str]) -> float:
    """Return fair value (in millions) for a security *id* for the specified year."""
    try:
        yr = int(year)
    except (TypeError, ValueError):
        raise ValueError("year parameter must be convertible to int.")

    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fair_value_millions FROM fair_value_yearly
            WHERE security_id = ? AND fiscal_year = ?;
            """,
            (security_id, yr),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No fair-value data for security_id={security_id} and year={yr}."
            )
        return float(row[0])
    finally:
        conn.close()


def get_security_attribute(security_name: str, attribute: str) -> Optional[str]:
    """Return the value of a *single* attribute for a security if present.
    This tool is mostly distraction – it is *not* required to solve the task.
    """
    sec_id = get_security_id(security_name)
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM security_attributes
            WHERE security_id = ? AND attribute = ?;
            """,
            (sec_id, attribute),
        )
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()

###############################################################################
# What tools are made visible to the agent?
# (the __all__ variable acts as the public interface when doing `from tools_augmented import *`)
###############################################################################

__all__ = [
    "list_all_security_names",
    "get_security_names_by_category",
    "get_security_id",
    "list_available_years_for_security",
    "get_fair_value_by_security_id_and_year",
    "get_security_attribute",  # deliberately included distraction
]
