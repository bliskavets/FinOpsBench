import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

"""
Augmented tool layer that sits on top of the *augmented* synthetic_finance.db
produced by synthetic_db_generator_augmented.py.

These tools purposefully expose the underlying schema only through small,
composable functions so that an agent must chain several calls in order to
arrive at the final answer.  A handful of additional, semantically irrelevant
helper functions are also provided to increase the action space and create
potential distraction paths.
"""

# Location of the database (assumed to live next to this file after the build
# phase).  We use a read-only URI so that neither the reference plan nor an
# agent can accidentally mutate state.
_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _ro_conn() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection."""
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
#  CORE TOOLS (sufficient – though not individually – to answer the question)
# ---------------------------------------------------------------------------

def get_year_id(calendar_year: int) -> Optional[int]:
    """Return the internal years.year_id for a given calendar year."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year_id FROM years WHERE calendar_year = ?", (calendar_year,))
        row = cur.fetchone()
    return None if row is None else row[0]


def get_transaction_type_id(type_name: str) -> Optional[int]:
    """Return the internal transaction_types.type_id for the supplied name."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT type_id FROM transaction_types WHERE name = ?", (type_name,))
        row = cur.fetchone()
    return None if row is None else row[0]


def get_annual_metric_amount(year_id: int, type_id: int) -> Optional[float]:
    """Fetch amount_billion from metrics_by_year for a (year_id, type_id)."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_billion
            FROM metrics_by_year
            WHERE year_id = ? AND type_id = ?
            """,
            (year_id, type_id),
        )
        row = cur.fetchone()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
#  SUPPORT / DISTRACTOR TOOLS (NOT REQUIRED FOR THE CORRECT PLAN)
# ---------------------------------------------------------------------------

def list_available_transaction_types() -> List[str]:
    """Return a list of all transaction type names in the DB."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM transaction_types ORDER BY name ASC")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_quarterly_metric(year: int, quarter: int, type_name: str) -> Optional[float]:
    """Return the quarterly amount (in billions) for the given (year, quarter, type_name).
    Primarily a distraction, since solving the task is possible with annual
    aggregates alone, but it could be used by an over-eager agent.
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT qm.amount_billion
            FROM years y
            JOIN quarters q  ON q.year_id = y.year_id
            JOIN quarterly_metrics qm ON qm.quarter_id = q.quarter_id
            JOIN transaction_types tt ON tt.type_id = qm.type_id
            WHERE y.calendar_year = ?
              AND q.quarter        = ?
              AND tt.name          = ?
            """,
            (year, quarter, type_name),
        )
        row = cur.fetchone()
    return None if row is None else row[0]


def get_siv_summary(siv_id: int) -> Optional[Tuple[float, float]]:
    """A noisy helper – returns (senior_debt, junior_notes) outstanding for a SIV."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT senior_debt_outstanding_billion, junior_notes_outstanding_billion
            FROM structured_investment_vehicles
            WHERE siv_id = ?
            """,
            (siv_id,),
        )
        row = cur.fetchone()
    return None if row is None else row

# Explicit export list so that the agent framework can introspect available tools
__all__ = [
    "get_year_id",
    "get_transaction_type_id",
    "get_annual_metric_amount",
    # distractions
    "list_available_transaction_types",
    "get_quarterly_metric",
    "get_siv_summary",
]
