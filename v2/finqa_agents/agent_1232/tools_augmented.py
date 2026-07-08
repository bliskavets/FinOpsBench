"""tools_augmented.py

A richer collection of domain-specific helper functions that sit on top of the
augmented synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

The design goal is to expose fine-grained, human-readable abstractions that an
agent can chain together in multiple ways – some short, some long – in order to
arrive at the quantity required by the benchmark question (the ratio between
2010 and 2009 net pre-tax catastrophe losses).

No function grants raw SQL access; every helper encapsulates a very specific
slice of information so that the agent must invoke several of them in the right
order to succeed.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple

# Default path where the database is created by the generator scripts.
_DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Low-level internal helper – NOT exposed to the agent.
# ---------------------------------------------------------------------------

def _open_ro(db_path: str = _DB_PATH):
    """Open a **read-only** SQLite connection so tools cannot mutate state."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public tool functions (exported – meant for the agent to call)
# ---------------------------------------------------------------------------

def list_all_years_with_events(db_path: str = _DB_PATH) -> List[int]:
    """Return every calendar year for which at least one catastrophe event exists."""
    conn = _open_ro(db_path)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT calendar_year FROM catastrophe_events ORDER BY calendar_year;")
    years = [int(row[0]) for row in cur.fetchall()]
    conn.close()
    return years


def get_event_ids_for_year(year: int, db_path: str = _DB_PATH) -> List[int]:
    """List *all* catastrophe event IDs that occurred within the specified year."""
    conn = _open_ro(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT event_id FROM catastrophe_events WHERE calendar_year = ? ORDER BY event_id;",
        (year,),
    )
    event_ids = [int(row[0]) for row in cur.fetchall()]
    conn.close()
    if not event_ids:
        raise ValueError(f"No catastrophe events recorded for year {year}.")
    return event_ids


def get_event_financials(event_id: int, db_path: str = _DB_PATH) -> Tuple[float, float, float]:
    """Return the (gross_loss, recovery_amount, cession_amount) tuple for an event."""
    conn = _open_ro(db_path)
    cur = conn.cursor()

    cur.execute(
        "SELECT gross_loss FROM catastrophe_events WHERE event_id = ?;",
        (event_id,),
    )
    row = cur.fetchone()
    if row is None:
        conn.close()
        raise ValueError(f"Event id {event_id} not found.")
    gross = float(row[0])

    cur.execute("SELECT recovery_amount FROM reinsurance_recoveries WHERE event_id = ?;", (event_id,))
    recovery = float(cur.fetchone()[0])

    cur.execute("SELECT cession_amount FROM corporate_cessions WHERE event_id = ?;", (event_id,))
    cession = float(cur.fetchone()[0])

    conn.close()
    return gross, recovery, cession


def calculate_event_net_loss(gross: float, recovery: float, cession: float) -> float:
    """Compute the net loss for a single event (before tax) rounded to one decimal."""
    return round(gross - recovery - cession, 1)


def sum_losses(losses: List[float]) -> float:
    """Aggregate a list of numeric loss amounts into a single total (rounded to one decimal)."""
    return round(sum(losses), 1)


def get_yearly_net_loss_from_summary(year: int, db_path: str = _DB_PATH) -> float:
    """Fetch the cached yearly net loss from the pre-computed summary table.

    This is a *shortcut* tool: an agent could fetch the answer more directly by
    calling this once per year, yet it still needs another hop (ratio) to solve
    the benchmark task.  The presence of both granular and summary-level tools
    introduces optionality into planning.
    """
    conn = _open_ro(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT net_pre_tax_loss FROM yearly_catastrophe_summary WHERE calendar_year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No summary data stored for year {year}.")
    return float(row[0])


def compute_ratio(numerator: float, denominator: float) -> float:
    """Utility math helper – return *numerator / denominator* rounded to two decimals."""
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero while computing ratio.")
    return round(numerator / denominator, 2)


# ---------------------------------------------------------------------------
# A couple of intentionally distracting/decoy tools (not required).
# ---------------------------------------------------------------------------

def get_average_gross_loss(year: int, db_path: str = _DB_PATH) -> float:
    """Return the average *gross* loss per event for a given year (decoy information)."""
    conn = _open_ro(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT AVG(gross_loss) FROM catastrophe_events WHERE calendar_year = ?;",
        (year,),
    )
    value = cur.fetchone()[0]
    conn.close()
    if value is None:
        raise ValueError(f"Year {year} not found.")
    return round(float(value), 2)


def list_event_names_for_year(year: int, db_path: str = _DB_PATH) -> List[str]:
    """Return the names of all events in a year (purely informational, a distraction)."""
    conn = _open_ro(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT event_name FROM catastrophe_events WHERE calendar_year = ? ORDER BY event_name;",
        (year,),
    )
    names = [str(row[0]) for row in cur.fetchall()]
    conn.close()
    return names
