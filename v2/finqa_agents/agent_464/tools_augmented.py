import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional, Dict

# ---------------------------------------------------------------------------
# tools_augmented.py  (STEP-6)
# ---------------------------------------------------------------------------
# A richer, more granular tool-layer that sits on top of the *augmented*
# synthetic database created in STEP-5.  The goal is to expose just enough
# business-level operations for an LLM agent to recover the correct answer
# while also offering a handful of tempting but ultimately irrelevant helper
# functions.  This increases the search space and therefore the difficulty.
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")

###########################################################################
# Private helpers – *not* meant to be called by the agent directly
###########################################################################

def _open_conn() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Expected database 'synthetic_finance.db' not found. "
            "Run synthetic_db_generator_augmented.py first."
        )
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _loan_id_by_name(conn: sqlite3.Connection, loan_name: str) -> Optional[int]:
    row = conn.execute("SELECT id FROM loans WHERE loan_name = ?;", (loan_name,)).fetchone()
    return None if row is None else row[0]

###########################################################################
# Public tools – these constitute the *API surface* available to an agent
###########################################################################


def list_all_loans() -> List[str]:
    """
    Return the names of **all** loans present in the synthetic database.

    This tool is intentionally broad so that an agent must decide which loan
    is relevant for a given question.
    """
    with _open_conn() as conn:
        rows = conn.execute("SELECT loan_name FROM loans ORDER BY loan_name;").fetchall()
    return [row[0] for row in rows]


def list_payment_level_years(loan_name: str, start_year: int, end_year: int) -> List[int]:
    """
    For *loan_name*, return every calendar year in the inclusive range
    `[start_year, end_year]` during which a **new** principal-payment level
    becomes effective.

    Example
    -------
    >>> list_payment_level_years("UK Acquisition Term Loan", 2008, 2011)
    [2008, 2010, 2011]
    """
    with _open_conn() as conn:
        lid = _loan_id_by_name(conn, loan_name)
        if lid is None:
            return []
        rows = conn.execute(
            """
            SELECT effective_year
            FROM payment_levels
            WHERE loan_id = ? AND effective_year BETWEEN ? AND ?
            ORDER BY effective_year;
            """,
            (lid, start_year, end_year),
        ).fetchall()
    return [r[0] for r in rows]


def get_quarterly_principal_amount(loan_name: str, effective_year: int) -> Optional[int]:
    """
    For *loan_name* and *effective_year*, return the scheduled **quarterly**
    principal payment amount (USD millions) that *starts* in that year.

    If the loan does not change its payment level in `effective_year`, the
    function returns `None` so that an agent can perform defensive checks.
    """
    with _open_conn() as conn:
        lid = _loan_id_by_name(conn, loan_name)
        if lid is None:
            return None
        row = conn.execute(
            """
            SELECT quarterly_amount_million
            FROM payment_levels
            WHERE loan_id = ? AND effective_year = ?;
            """,
            (lid, effective_year),
        ).fetchone()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Additional (distractor) helpers – increase branching factor for the agent
# ---------------------------------------------------------------------------

def list_quarterly_payments(loan_name: str, start_year: int, end_year: int) -> List[Tuple[str, int]]:
    """
    Return **every** quarterly principal cash outflow (payment_date, amount)
    for *loan_name* within `[start_year, end_year]`.

    The function is *not* necessary to compute the answer to our target
    question but is purposefully exposed to lure less strategic agents into
    summing dozens of rows instead of focusing on the smaller `payment_levels`
    abstraction that leads to the concise solution.
    """
    with _open_conn() as conn:
        lid = _loan_id_by_name(conn, loan_name)
        if lid is None:
            return []
        rows = conn.execute(
            """
            SELECT payment_date, amount_million
            FROM payments
            WHERE loan_id = ? AND substr(payment_date, 1, 4) BETWEEN ? AND ?
            ORDER BY payment_date;
            """,
            (lid, str(start_year), str(end_year)),
        ).fetchall()
    return [(dt, amt) for (dt, amt) in rows]


###########################################################################
# Convenience – full schedule dump (could be useful but also noisy)
###########################################################################

def describe_payment_schedule(loan_name: str) -> List[Dict[str, int]]:
    """
    Return *all* payment level milestones for the supplied loan as a list of
    dicts `{"effective_year": <int>, "quarterly_amount_million": <int>}`.
    """
    with _open_conn() as conn:
        lid = _loan_id_by_name(conn, loan_name)
        if lid is None:
            return []
        rows = conn.execute(
            """
            SELECT effective_year, quarterly_amount_million
            FROM payment_levels
            WHERE loan_id = ? ORDER BY effective_year;
            """,
            (lid,),
        ).fetchall()
    return [{"effective_year": y, "quarterly_amount_million": amt} for (y, amt) in rows]