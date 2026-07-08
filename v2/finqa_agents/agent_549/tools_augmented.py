import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

"""
tools_augmented.py
---------------------------------------------------------------------
A richer set of *tool functions* that sit on top of the *augmented* 
SQLite database produced by `synthetic_db_generator_augmented.py`.

Only these functions are available to an LLM-based agent; they purposefully
expose the information piecemeal so that the agent needs to perform several
reasoning / lookup hops before it can derive the final answer.
---------------------------------------------------------------------
"""

# Location of the database relative to this file
DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ------------------------------------------------------------------
# Helper – read-only DB connection
# ------------------------------------------------------------------

def _get_ro_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the finance DB."""
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ------------------------------------------------------------------
# Top-level discovery tools
# ------------------------------------------------------------------

def list_expiration_years() -> List[int]:
    """Return the distinct option expiration years available in the database."""
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT year FROM expirations ORDER BY year")
        return [row[0] for row in cur.fetchall()]


def fetch_contract_ids_by_year(expiration_year: int) -> List[int]:
    """Return **only** the internal identifiers of contracts expiring in *year*.
    No other attributes are revealed by this function.
    """
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT c.id
            FROM contracts AS c
            JOIN expirations AS e ON e.id = c.expiration_id
            WHERE e.year = ?
            ORDER BY c.id
            """,
            (expiration_year,),
        )
        return [row[0] for row in cur.fetchall()]


# ------------------------------------------------------------------
# Mid-level inspection tools (operate on a *single* contract id)
# ------------------------------------------------------------------

def get_contract_summary(contract_id: int) -> Dict[str, Optional[str]]:
    """Return a human-oriented summary of the specified contract.

    Keys in the returned dict:
        id               → contract id (int)
        option_type      → e.g. "put", "call", "swap"
        expiration_year  → int (e.g. 2009)
        volume_per_day   → int
        description      → arbitrary text
    """
    query = (
        """
        SELECT c.id, ot.name, e.year, c.volume_per_day, c.description
        FROM contracts         AS c
        JOIN option_types      AS ot ON ot.id = c.option_type_id
        JOIN expirations       AS e  ON e.id  = c.expiration_id
        WHERE c.id = ?
        """
    )
    with _get_ro_connection() as conn:
        cur = conn.execute(query, (contract_id,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No contract found with id={contract_id}.")

    cid, opt_type, year, vol, descr = row
    return {
        "id": cid,
        "option_type": opt_type,
        "expiration_year": year,
        "volume_per_day": vol,
        "description": descr,
    }


def list_term_types_for_contract(contract_id: int) -> List[str]:
    """Return the list of *term_type* strings stored for the contract."""
    with _get_ro_connection() as conn:
        cur = conn.execute(
            "SELECT DISTINCT term_type FROM price_terms WHERE contract_id = ?",
            (contract_id,),
        )
        return [row[0] for row in cur.fetchall()]


def get_price_for_contract_and_term(contract_id: int, term_type: str) -> float:
    """Fetch the *price* associated with (*contract_id*, *term_type*).

    Raises
    ------
    ValueError
        If no row matching the criteria exists.
    """
    term_type = term_type.strip().lower()
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT price
            FROM price_terms
            WHERE contract_id = ? AND LOWER(term_type) = ?
            """,
            (contract_id, term_type),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No price term '{term_type}' found for contract id={contract_id}."
            )
    return float(row[0])


# ------------------------------------------------------------------
# Convenience (multi-row) aggregation tool – intentionally *not* specific to
# the exact question so that the agent still needs to pick the right arguments.
# ------------------------------------------------------------------

def aggregate_prices(expiration_year: int, option_type: str, term_type: str) -> List[float]:
    """Return a list of prices that satisfy the three filters provided.

    Parameters
    ----------
    expiration_year : int
        Year in which the option expires.
    option_type : str
        "put", "call", "swap", …
    term_type : str
        e.g. "average_exercise", "fixed_swap_price".  Case-insensitive.
    """
    option_type = option_type.strip().lower()
    term_type = term_type.strip().lower()

    query = (
        """
        SELECT pt.price
        FROM price_terms AS pt
        JOIN contracts    AS c  ON c.id  = pt.contract_id
        JOIN option_types AS ot ON ot.id = c.option_type_id
        JOIN expirations  AS e  ON e.id  = c.expiration_id
        WHERE e.year = ? AND ot.name = ? AND LOWER(pt.term_type) = ?
        """
    )
    with _get_ro_connection() as conn:
        cur = conn.execute(query, (expiration_year, option_type, term_type))
        return [row[0] for row in cur.fetchall()]


# ------------------------------------------------------------------
# *Distractor* tool – completely irrelevant for answering the given question.
# ------------------------------------------------------------------

def get_random_mark_prices(contract_id: int, n: int = 3) -> List[float]:
    """Return up to *n* historical daily mark prices for the contract (random).
    This data is **not** useful for solving the target task but could mislead
    an inattentive agent.
    """
    query = (
        """
        SELECT mark_price
        FROM price_history
        WHERE contract_id = ?
        ORDER BY RANDOM()
        LIMIT ?
        """
    )
    with _get_ro_connection() as conn:
        cur = conn.execute(query, (contract_id, n))
        return [row[0] for row in cur.fetchall()]