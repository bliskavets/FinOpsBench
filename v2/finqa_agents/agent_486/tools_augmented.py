import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple, Optional

"""tools_augmented.py
----------------------
A richer set of tools that operate on the *augmented* synthetic finance
SQLite database produced by `synthetic_db_generator_augmented.py`.

The tools are purposely decomposed so that an agent has to take multiple
steps (multi-hop reasoning) to arrive at the required information.  Some
additional helper tools are exposed that are *not* necessary for the final
answer and may act as distractions for less capable agents.
"""

# ---------------------------------------------------------------------------
# Internal constants / helpers
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _get_ro_connection():
    """Return a *read-only* SQLite connection to the synthetic DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Exported tools
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return the list of company names present in the database.

    This tool is *not* required to answer the target question but might be
    helpful in other, broader scenarios.  It also serves as a potential
    distraction because multiple companies are present in the DB.
    """
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT name FROM companies ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_company_id_by_name(company_name: str) -> Optional[int]:
    """Return the internal company_id given a human-readable company name.

    Parameters
    ----------
    company_name : str
        Exact company name string (case-insensitive match).

    Returns
    -------
    Optional[int]
        The integer company_id if found, otherwise ``None``.
    """
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT id FROM companies WHERE LOWER(name) = LOWER(?)
            """,
            (company_name,),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


def get_beginning_balance(company_id: int, year: int) -> int:
    """Fetch the *beginning* allowance balance (in millions) for a company."""
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT beginning_balance
            FROM allowance_balances
            WHERE company_id = ? AND year = ?;
            """,
            (company_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No beginning balance for company_id={company_id}, year={year}")
        return row[0]


def get_ending_balance(company_id: int, year: int) -> int:
    """Fetch the *ending* allowance balance (in millions) for a company."""
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT ending_balance
            FROM allowance_balances
            WHERE company_id = ? AND year = ?;
            """,
            (company_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No ending balance for company_id={company_id}, year={year}")
        return row[0]


def get_allowance_movements(company_id: int, year: int) -> List[Tuple[str, int]]:
    """Return the list of allowance movements for a company and fiscal year.

    Each element is a tuple of ``(movement_type, amount_in_millions)``.
    This granular information is not strictly necessary for the target
    question but could be used by an agent to *derive* beginning / ending
    balances indirectly and thus offers alternative reasoning paths.
    """
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT movement_type, amount
            FROM allowance_movements
            WHERE company_id = ? AND year = ?
            ORDER BY id;
            """,
            (company_id, year),
        )
        return [(row[0], row[1]) for row in cur.fetchall()]


__all__ = [
    "list_companies",
    "get_company_id_by_name",
    "get_beginning_balance",
    "get_ending_balance",
    "get_allowance_movements",
]