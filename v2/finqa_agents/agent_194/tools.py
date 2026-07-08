import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

############################################
# Helper
############################################

def _fetch_single(query: str, params: tuple) -> Optional[int]:
    """Utility to fetch a single integer result from the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]

############################################
# TOOLS (exposed to the agent)
############################################

def get_balance_2009(contract_type: str) -> int:
    """
    Retrieve the 2009 balance (in thousands of dollars) that sits in Accumulated Other Comprehensive Loss (AOCI)
    for the specified derivative contract type.

    Parameters
    ----------
    contract_type : str
        The exact name of the derivative contract type you are interested in, e.g. "interest rate swaps".

    Returns
    -------
    int
        The balance for 2009 expressed as a positive or negative integer number of thousands of dollars.
    """
    result = _fetch_single(
        "SELECT balance_2009 FROM aoci_balances WHERE contract_type = ? COLLATE NOCASE",
        (contract_type,),
    )
    if result is None:
        raise ValueError(f"No 2009 balance found for contract type '{contract_type}'.")
    return result


def get_balance_2008(contract_type: str) -> int:
    """
    Retrieve the 2008 balance (in thousands of dollars) that sits in Accumulated Other Comprehensive Loss (AOCI)
    for the specified derivative contract type.

    Parameters
    ----------
    contract_type : str
        The exact name of the derivative contract type you are interested in, e.g. "interest rate swaps".

    Returns
    -------
    int
        The balance for 2008 expressed as a positive or negative integer number of thousands of dollars.
    """
    result = _fetch_single(
        "SELECT balance_2008 FROM aoci_balances WHERE contract_type = ? COLLATE NOCASE",
        (contract_type,),
    )
    if result is None:
        raise ValueError(f"No 2008 balance found for contract type '{contract_type}'.")
    return result


def subtract(value_a: int, value_b: int) -> int:
    """
    Subtract one integer value from another.

    This helper exists so the agent can perform arithmetic without relying on the LLM to do math internally.
    Given two integers it returns `value_a - value_b`.

    Parameters
    ----------
    value_a : int
        The minuend (number to subtract from).
    value_b : int
        The subtrahend (number that will be subtracted).

    Returns
    -------
    int
        The algebraic difference `value_a - value_b`.
    """
    return value_a - value_b
