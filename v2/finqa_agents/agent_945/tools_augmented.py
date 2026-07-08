import os
import sqlite3
from pathlib import Path
from typing import List, Dict, Optional, Tuple

"""
Augmented toolset for interacting with the synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

Goals when designing the tool layer:
1.  Keep database access abstracted away from the agent.
2.  Allow *multiple* possible paths to obtain the answer (multi-hop).
3.  Introduce a few plausible but ultimately irrelevant tools as distractions.

The **minimum** tool chain required for the correct solution is
   get_recent_years  ->  get_quarterly_catastrophe_losses  ->  (agent sums)

The summary table can offer a shorter path, yet the reference plan purposely
uses the *detail* route to maintain the multi-hop nature of the task.
"""

###############################################################################
# Internal helpers                                                            #
###############################################################################
_DB_ENV_VAR = "SYNTHETIC_FINANCE_DB_PATH"
_DEFAULT_DB_PATH = Path("synthetic_finance.db")


def _get_db_path() -> Path:
    """Return the path to the SQLite DB (env-var override supported)."""
    return Path(os.environ.get(_DB_ENV_VAR, _DEFAULT_DB_PATH))


def _get_ro_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic DB."""
    db_path = _get_db_path()
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file not found at {db_path.resolve()}. Did you run the "
            "synthetic_db_generator_augmented.py script?"
        )
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###############################################################################
# Public tools (the functions an agent can invoke)                            #
###############################################################################

def get_recent_years(n: int) -> List[int]:
    """Return the *n* most recent calendar years that have catastrophe data.

    Years are returned **in descending order** (e.g. `[2017, 2016, 2015]`).
    The actual loss values are *not* returned – a follow-up tool call is
    required to retrieve them, ensuring the need for multi-hop reasoning.
    """
    if n <= 0:
        return []
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT year FROM catastrophe_losses_summary ORDER BY year DESC LIMIT ?",
            (n,),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_quarterly_catastrophe_losses(year: int) -> List[Tuple[int, float]]:
    """Return a list of `(quarter, loss_million)` tuples for a given *year*.

    Example output for a synthetic year::
        [(1, 120.5), (2, 75.1), (3, 60.4), (4, 45.2)]

    The agent must sum these values to obtain the annual total.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT quarter, loss_million
            FROM   catastrophe_loss_details
            WHERE  year = ?
            ORDER BY quarter ASC
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [(int(q), float(loss)) for q, loss in rows]


def get_annual_catastrophe_loss_summary(year: int) -> Optional[float]:
    """Return the *summary* pre-tax catastrophe loss for *year* (if any).

    This is an alternative (single-hop) route that an agent *could* choose,
    but the reference solution purposefully avoids it to keep the chain longer.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT pre_tax_loss_million FROM catastrophe_losses_summary WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])

# ---------------------------- DISTRACTOR TOOLS ----------------------------- #

def get_market_index_level(as_of_date: str, index_name: str) -> Optional[float]:
    """Return the level of a market index (e.g. S&P 500) at a given date.

    This tool is **irrelevant** for the current question but looks tempting.
    Dates are expected in `YYYY-MM-DD` format.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT level FROM market_indices
            WHERE  as_of = ? AND index_name = ?
            """,
            (as_of_date, index_name),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def list_reinsurance_contracts(year: int) -> List[Tuple[str, str, float]]:
    """Return reinsurance contracts for *year* `(contract_name, coverage, limit)`.

    Another plausible but ultimately unnecessary tool for answering the target
    question.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT contract_name, coverage, limit_million
            FROM   reinsurance_contracts
            WHERE  year = ?
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [(c, cov, float(lim)) for c, cov, lim in rows]

###############################################################################
# Convenience mapping (optional – handy for agent wire-up)                    #
###############################################################################
EXPOSED_TOOL_FUNCS = {
    fun.__name__: fun
    for fun in [
        get_recent_years,
        get_quarterly_catastrophe_losses,
        get_annual_catastrophe_loss_summary,
        get_market_index_level,
        list_reinsurance_contracts,
    ]
}