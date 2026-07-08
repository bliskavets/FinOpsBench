"""tools_augmented.py
-------------------------------------------------
A richer collection of tool abstractions that sit on
 top of the *augmented* synthetic database generated
 by ``synthetic_db_generator_augmented.py``.

Each callable is meant to be used by an LLM-powered
 agent through a tool-calling interface.  Where
 sensible, individual pieces of logic have been broken
 up so that multi-hop reasoning is required to reach
 the correct answer.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools) -----------------------------------
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _connect() -> sqlite3.Connection:
    """Return a sqlite connection to the synthetic database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at {_DB_PATH}. Have you run the "
            "augmented DB generator?"
        )
    return sqlite3.connect(str(_DB_PATH))


# ---------------------------------------------------------------------------
# TOOL 1 --------------------------------------------------------------------
# ---------------------------------------------------------------------------

def resolve_account_id(account_name_or_alias: str) -> int:
    """Resolve an account *name or alias* to its canonical integer id.

    Parameters
    ----------
    account_name_or_alias : str
        Either the exact name appearing in the *accounts* table or any alias
        present in *account_aliases*.

    Returns
    -------
    int
        The canonical *account_id*.
    """
    con = _connect()
    cur = con.cursor()

    # Direct name lookup
    cur.execute(
        "SELECT account_id FROM accounts WHERE account_name = ?;",
        (account_name_or_alias,),
    )
    row = cur.fetchone()
    if row is not None:
        con.close()
        return int(row[0])

    # Alias lookup (may involve join)
    cur.execute(
        "SELECT canonical_id FROM account_aliases WHERE alias = ?;",
        (account_name_or_alias,),
    )
    row = cur.fetchone()
    con.close()

    if row is None:
        raise ValueError(
            f"'{account_name_or_alias}' could not be resolved to any known account."
        )
    return int(row[0])


# ---------------------------------------------------------------------------
# TOOL 2 --------------------------------------------------------------------
# ---------------------------------------------------------------------------

def get_year_end_balance(account_id: int, fiscal_year: int) -> float:
    """Return the December-31 (year-end) balance for *account_id* and *fiscal_year*.

    The function purposefully requires callers to know the *account_id* as a
    separate resolution step (see :pyfunc:`resolve_account_id`).
    """
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT balance
        FROM year_end_balances
        WHERE account_id = ? AND fiscal_year = ? AND period_code = 'DEC31';
        """,
        (account_id, fiscal_year),
    )
    row = cur.fetchone()
    con.close()
    if row is None:
        raise ValueError(
            f"No December-31 balance found for account_id={account_id} in {fiscal_year}."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 3 --------------------------------------------------------------------
# ---------------------------------------------------------------------------

def list_balances_for_account(
    account_id: int,
    start_year: int,
    end_year: int,
    include_interim: bool = False,
) -> List[Tuple[int, str, float]]:
    """Retrieve balances for a given account across multiple years.

    Parameters
    ----------
    account_id : int
    start_year, end_year : int
        Inclusive year boundaries.
    include_interim : bool, default False
        If *True*, include interim fiscal periods (e.g. MAR31) as well as
        DEC31.  This can be used by an agent to explore extra data but is *not*
        required for the target question.

    Returns
    -------
    list[tuple]
        Each tuple contains *(year, period_code, balance)*.
    """
    con = _connect()
    cur = con.cursor()

    if include_interim:
        cur.execute(
            """
            SELECT fiscal_year, period_code, balance
            FROM year_end_balances
            WHERE account_id = ? AND fiscal_year BETWEEN ? AND ?
            ORDER BY fiscal_year, period_code;
            """,
            (account_id, start_year, end_year),
        )
    else:
        cur.execute(
            """
            SELECT fiscal_year, period_code, balance
            FROM year_end_balances
            WHERE account_id = ? AND fiscal_year BETWEEN ? AND ? AND period_code = 'DEC31'
            ORDER BY fiscal_year;
            """,
            (account_id, start_year, end_year),
        )
    rows = cur.fetchall()
    con.close()
    return [(int(y), p, float(b)) for y, p, b in rows]


# ---------------------------------------------------------------------------
# TOOL 4 --------------------------------------------------------------------
# ---------------------------------------------------------------------------

def compute_abs_difference(value1: float, value2: float) -> float:
    """Return *|value1 − value2|* as a float."""
    return abs(value1 - value2)


# ---------------------------------------------------------------------------
# TOOL 5 (informational / potential distraction) ----------------------------
# ---------------------------------------------------------------------------

def describe_account(account_name_or_alias: str) -> str:
    """Return a plain-English description of an account’s financial meaning.

    At present only a subset of common accounts have canned descriptions.  For
    all others, a generic sentence is returned.  This tool is not required to
    compute numeric answers but can assist an agent in reasoning.
    """
    name_lower = account_name_or_alias.lower()
    if "allowance" in name_lower or "doubtful" in name_lower or "bad debt" in name_lower:
        return (
            "The allowance for uncollectible (doubtful) accounts is a contra-asset "
            "that offsets accounts receivable and represents amounts the company "
            "does not expect to collect from customers. It carries a credit (negative) "
            "balance."
        )
    return (
        f"No detailed description is available for '{account_name_or_alias}'. "
        "It is an account used in standard double-entry bookkeeping."
    )


# ---------------------------------------------------------------------------
# TOOL 6 (possible red-herring) ---------------------------------------------
# ---------------------------------------------------------------------------

def get_random_period_balance(account_name_or_alias: str, fiscal_year: int) -> float:
    """Return the balance for a *random* fiscal period of the requested account.

    This utility can be used to explore the database but its output is not
    guaranteed to correspond to year-end figures.  Rely on it with caution.
    """
    import random

    acc_id = resolve_account_id(account_name_or_alias)
    con = _connect()
    cur = con.cursor()
    cur.execute(
        """
        SELECT balance
        FROM year_end_balances
        WHERE account_id = ? AND fiscal_year = ?;
        """,
        (acc_id, fiscal_year),
    )
    rows = [r[0] for r in cur.fetchall()]
    con.close()
    if not rows:
        raise ValueError("No balances available for the supplied parameters.")
    return float(random.choice(rows))


# ---------------------------------------------------------------------------
# Public re-export list ------------------------------------------------------
# ---------------------------------------------------------------------------

__all__ = [
    # primary path tools
    "resolve_account_id",
    "get_year_end_balance",
    "compute_abs_difference",
    "list_balances_for_account",
    # supplementary / informational
    "describe_account",
    "get_random_period_balance",
]
