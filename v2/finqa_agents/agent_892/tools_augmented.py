import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Augmented toolbox for interacting (indirectly) with the synthetic_finance.db
# produced by synthetic_db_generator_augmented.py.
# ---------------------------------------------------------------------------
#  NOTE:  No tool exposes raw SQL or full-table dumps.  Each tool is an
#         *abstraction* around a specific, narrowly-scoped information need so
#         that an LLM agent must chain several of them together to solve the
#         task.  Some tools purposely return information that is *not* needed
#         for the final answer ("distractors") to increase reasoning
#         complexity.
# ---------------------------------------------------------------------------

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Low-level helper (not exposed as a tool) ####################################
###############################################################################

def _fetch_one(query: str, params: Tuple, db_path: Path = DEFAULT_DB_PATH):
    """Run a SELECT that returns a single row with one column (or None)."""
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def _fetch_all(query: str, params: Tuple = (), db_path: Path = DEFAULT_DB_PATH) -> List[Tuple]:
    """Run a SELECT that returns *all* rows."""
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

###############################################################################
# Exposed tools ###############################################################
###############################################################################

def search_accounts(keyword: str) -> List[Tuple[int, str]]:
    """
    Return a list of (account_id, account_name) tuples for accounts whose names
    contain the given keyword case-insensitively.

    This tool intentionally may return *multiple* matches to force the agent to
    pick the correct account before proceeding.
    """
    like_pattern = f"%{keyword.lower()}%"
    rows = _fetch_all(
        """
        SELECT id, name
        FROM accounts
        WHERE LOWER(name) LIKE ?
        ORDER BY name
        """,
        (like_pattern,),
    )
    return rows  # type: ignore[return-value]


def get_account_id_exact(account_name: str) -> Optional[int]:
    """Return the unique account_id whose *exact* name matches account_name."""
    return _fetch_one(
        """
        SELECT id FROM accounts WHERE name = ?
        """,
        (account_name,),
    )


def get_fiscal_year_id(year: int) -> Optional[int]:
    """Return internal fiscal_year_id for the calendar year provided."""
    return _fetch_one(
        """
        SELECT id FROM fiscal_years WHERE year = ?
        """,
        (year,),
    )


def get_rollforward_amount(account_id: int, fiscal_year_id: int, entry_type: str) -> Optional[int]:
    """
    Fetch the roll-forward amount (in USD thousands) for the given composite key
    (account_id, fiscal_year_id, entry_type).

    entry_type must be one of: 'beginning', 'expense', 'ending'.
    """
    return _fetch_one(
        """
        SELECT amount_usd_thousands
        FROM rollforward_entries
        WHERE account_id = ? AND fiscal_year_id = ? AND entry_type = ?
        """,
        (account_id, fiscal_year_id, entry_type),
    )


def list_entry_types(account_id: int, fiscal_year_id: int) -> List[str]:
    """
    Return the list of entry_types stored for the specified account/year.  This
    tool is *not* strictly necessary to solve the task but adds another hop an
    agent might explore.
    """
    rows = _fetch_all(
        """
        SELECT DISTINCT entry_type
        FROM rollforward_entries
        WHERE account_id = ? AND fiscal_year_id = ?
        ORDER BY entry_type
        """,
        (account_id, fiscal_year_id),
    )
    return [r[0] for r in rows]


def get_percentage_change(begin_amount: int, end_amount: int) -> str:
    """
    Convenience arithmetic helper that returns the percent change from begin to
    end rounded to one decimal place with a percent sign.  Though this could be
    computed outside the toolbox, exposing it encourages the agent to call an
    additional tool.
    """
    if begin_amount == 0:
        raise ValueError("Cannot compute percentage change from a zero base.")
    pct = (end_amount - begin_amount) / begin_amount * 100.0
    return f"{round(pct, 1)}%"

###############################################################################
# Distractor / auxiliary tools ################################################
###############################################################################

def get_expense_amount(account_id: int, fiscal_year_id: int) -> Optional[int]:
    """
    Return the 'expense' (or benefit) amount within the roll-forward.  This is
    NOT needed for the final answer but mimics realistic analytical tasks and
    can mislead simplistic agents.
    """
    return get_rollforward_amount(account_id, fiscal_year_id, "expense")


def list_all_accounts() -> List[str]:
    """
    Return *only* the names of every account in the system (no IDs).  Presented
    mainly as a distraction.
    """
    rows = _fetch_all("SELECT name FROM accounts ORDER BY name")
    return [r[0] for r in rows]
