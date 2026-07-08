import os
import sqlite3
from typing import List, Dict, Union

"""
This file exposes high-level helper functions ("tools") that an agent can
invoke to retrieve specific pieces of information from the synthetic finance
SQLite data-base created by `synthetic_db_generator.py`.

Every function is intentionally narrow and self-describing so that an agent can
compose multiple tool calls in order to derive the final answer.  The correct
solution for the current task can be achieved by at least two hops:
    1. Call `fetch_balance_for_year` twice (for 2009 and 2008) to obtain the
       two balances.
    2. Pass the two numeric results into `compute_average` to get the average
       balance.

Extra helper tools such as `list_years_for_contract` are included to increase
breadth – an agent might inspect what years are available before fetching
specific values, but this information is not strictly required to solve the
problem.
"""

# ---------------------------------------------------------------------------
# Internal helpers (not meant to be used directly by the agent)
# ---------------------------------------------------------------------------

_DB_PATH_ENV = "SYNTHETIC_FINANCE_DB"
_DEFAULT_DB_PATH = "synthetic_finance.db"

def _get_db_connection() -> sqlite3.Connection:
    """Return a SQLite connection to the synthetic finance database."""
    db_path = os.environ.get(_DB_PATH_ENV, _DEFAULT_DB_PATH)
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"The database file '{db_path}' does not exist. Make sure to run "
            "synthetic_db_generator.py before using the tools."
        )
    return sqlite3.connect(db_path)

# ---------------------------------------------------------------------------
# Public tools (these are the functions the agent can call)
# ---------------------------------------------------------------------------

def list_available_contract_types() -> List[str]:
    """Return a list of all distinct derivative contract types stored.

    Useful if an agent first wants to explore what data is available before
    requesting concrete balances.
    """
    with _get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT contract_type FROM unrealized_loss_balances")
        rows = cur.fetchall()
        return [row[0] for row in rows]


def list_years_for_contract(contract_type: str) -> List[int]:
    """Return the list of years for which balance data exists for the contract.

    Parameters
    ----------
    contract_type: str
        The exact name of the contract type (e.g., "interest rate swaps").
    """
    with _get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT year FROM unrealized_loss_balances WHERE contract_type = ? ORDER BY year",
            (contract_type,),
        )
        rows = cur.fetchall()
        return [row[0] for row in rows]


def fetch_balance_for_year(contract_type: str, year: int) -> int:
    """Return the balance (in thousands) for the specified contract and year.

    This is the core primitive needed for the task.
    """
    with _get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT balance FROM unrealized_loss_balances
            WHERE contract_type = ? AND year = ?
            """,
            (contract_type, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No balance found for contract type '{contract_type}' in year {year}."
            )
        return row[0]


def compute_average(numbers: List[Union[int, float]]) -> float:
    """Compute and return the arithmetic mean of the provided numeric values."""
    if not numbers:
        raise ValueError("Input list for average computation is empty.")
    return sum(numbers) / len(numbers)

# A convenience export list that some agent frameworks can introspect
__all__ = [
    "list_available_contract_types",
    "list_years_for_contract",
    "fetch_balance_for_year",
    "compute_average",
]