import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Configuration – where the synthetic DB lives relative to this file
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _get_conn():
    """Return a context-managed connection to the synthetic finance DB."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these are the functions an agent can call
# ---------------------------------------------------------------------------

# NOTE: Every function contains a detailed docstring so that an LLM agent can
# infer how and when to use it.  The set purposefully includes a mix of
# relevant and irrelevant helpers – the correct answer is still reachable, but
# only via the right subset of tools.

# ---------------------------------------------------------------------------
# Generic account discovery helpers
# ---------------------------------------------------------------------------

def list_all_accounts() -> List[Tuple[int, str, str]]:
    """Return *all* accounts in the system.

    Output format: list of tuples ``(account_id, name, category)`` sorted by
    ``account_id`` ascending.  This function is intentionally broad and will
    likely return many accounts that are not needed for a specific task.
    """
    with _get_conn() as conn:
        cur = conn.execute("SELECT account_id, name, category FROM accounts ORDER BY account_id;")
        return cur.fetchall()


def list_account_ids_by_category(category: str) -> List[int]:
    """Return IDs of all accounts that belong to *category*.

    Example:
        >>> list_account_ids_by_category("interest_penalty_liability")
        [1, 2]
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT account_id FROM accounts WHERE category = ? ORDER BY account_id;",
            (category,),
        )
        return [row[0] for row in cur.fetchall()]


def get_account_name(account_id: int) -> str:
    """Return the human-readable name of *account_id*.

    This helper is **not** required to solve the current liability question but
    can assist an agent in understanding intermediate results.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT name FROM accounts WHERE account_id = ?;",
            (account_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown account_id {account_id}.")
        return row[0]

# ---------------------------------------------------------------------------
# Balance retrieval helpers
# ---------------------------------------------------------------------------

def get_year_end_balance(account_id: int, year: int) -> float:
    """Return the year-end (December 31) balance for *account_id* in *year*.

    All balances are expressed in **millions** of USD.  A missing row raises
    ``ValueError``.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT amount_million
            FROM account_balances
            WHERE account_id = ? AND year = ?;
            """,
            (account_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No balance recorded for account {account_id} in year {year}.")
        return float(row[0])


def sum_balances_for_account_ids(account_ids: List[int], year: int) -> float:
    """Return the **sum** of balances for *account_ids* in *year*.

    This convenience helper performs the aggregation in the database so that an
    agent can avoid multiple separate calls.  Using it is *optional*; an agent
    could also loop over ``get_year_end_balance`` instead.
    """
    if not account_ids:
        return 0.0
    placeholders = ",".join("?" for _ in account_ids)  # e.g. "?, ?, ?"
    query = (
        f"SELECT COALESCE(SUM(amount_million), 0) FROM account_balances "
        f"WHERE year = ? AND account_id IN ({placeholders});"
    )
    with _get_conn() as conn:
        cur = conn.execute(query, (year, *account_ids))
        total = cur.fetchone()[0]
        return float(total)

# ---------------------------------------------------------------------------
# Convenience & decoy helpers (potential distractions)
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return all calendar years that have *any* recorded balances."""
    with _get_conn() as conn:
        cur = conn.execute("SELECT DISTINCT year FROM account_balances ORDER BY year;")
        return [row[0] for row in cur.fetchall()]


def get_random_revenue_figure(year: int) -> Optional[float]:
    """Return a made-up revenue figure (in millions) for *year*.

    This tool is intentionally irrelevant to the liability question and may
    serve as a red herring.  If the requested year lacks a revenue account, the
    function returns ``None`` rather than raising.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT amount_million FROM account_balances b
            JOIN accounts a USING (account_id)
            WHERE a.category = 'revenue' AND b.year = ?
            ORDER BY account_id LIMIT 1;
            """,
            (year,),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])
