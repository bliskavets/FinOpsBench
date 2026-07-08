"""tools_augmented.py
A richer toolset that operates on the *augmented* synthetic finance
SQLite database produced by ``synthetic_db_generator_augmented.py``.

The tools are intentionally more granular than in the basic version so
that an agent needs to chain several of them to retrieve the bonus
-depreciation percentage for a given year.  A handful of purely
"distracting" tools is also provided – they expose data that is *not*
necessary for solving the target question but look tempting.

All tools return *Python* data structures (lists, dicts, ints, etc.) so
that the calling agent can easily inspect the outputs and decide its
next step.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Any

# Path to the SQLite database – the generator script always writes here
DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers (not exposed as tools)
###############################################################################

def _connect():
    """Return a new SQLite connection with FK enforcement on."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found – did you run the generator?"
        )
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row  # enables dict-like access
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _rows_to_dicts(rows: List[sqlite3.Row]) -> List[Dict[str, Any]]:
    """Convert a list of sqlite3.Row objects into plain dicts."""
    return [dict(r) for r in rows]

###############################################################################
# TOOL 1 – Discover legislative acts
###############################################################################

def list_legislative_acts() -> List[Dict[str, Any]]:
    """Return all legislative acts stored in the DB.

    Output example::
        [
            {"act_id": 1, "act_name": "Tax Relief ...", "enactment_date": "2010-12-17"},
            {"act_id": 2, "act_name": "Economic Stimulus Act of 2008", "enactment_date": "2008-02-13"}
        ]
    """
    with _connect() as con:
        cur = con.execute(
            "SELECT act_id, act_name, enactment_date FROM acts ORDER BY act_id;"
        )
        return _rows_to_dicts(cur.fetchall())

###############################################################################
# TOOL 2 – Examine provisions within an act
###############################################################################

def list_provisions_for_act(act_id: int) -> List[Dict[str, Any]]:
    """List provision titles that belong to a specific legislative *act*.

    Arguments
    ---------
    act_id : int
        The primary-key identifier obtained from `list_legislative_acts()`.

    Returns
    -------
    list of dicts with keys: provision_id, act_id, provision_title
    """
    with _connect() as con:
        cur = con.execute(
            """
            SELECT provision_id, act_id, provision_title
            FROM provisions
            WHERE act_id = ?
            ORDER BY provision_id;
            """,
            (act_id,),
        )
        return _rows_to_dicts(cur.fetchall())

###############################################################################
# TOOL 3 – Reveal years for which bonus depreciation data exist
###############################################################################

def list_bonus_depreciation_years_for_provision(provision_id: int) -> List[int]:
    """Return all calendar years that have a bonus depreciation entry
    under the specified *provision*.
    """
    with _connect() as con:
        cur = con.execute(
            "SELECT year FROM bonus_depreciation_rates WHERE provision_id = ? ORDER BY year;",
            (provision_id,),
        )
        return [int(r[0]) for r in cur.fetchall()]

###############################################################################
# TOOL 4 – Get the bonus-depreciation rate (%), given provision & year
###############################################################################

def get_bonus_depreciation_rate(provision_id: int, year: int) -> int:
    """Look up the *bonus depreciation* percentage for a particular year
    within the context of a provision.

    Raises ValueError if the (provision_id, year) pair is missing.
    """
    with _connect() as con:
        cur = con.execute(
            """
            SELECT bonus_rate_percent
            FROM bonus_depreciation_rates
            WHERE provision_id = ? AND year = ?;
            """,
            (provision_id, year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No bonus-depreciation record for provision_id={provision_id}, year={year}")
    return int(row[0])

###############################################################################
# ----  Distracting / not-needed tools  -------------------------------------
###############################################################################

def get_economic_indicator(indicator_name: str, year: int) -> float:
    """Return the value of a macro-economic indicator (noise tool)."""
    with _connect() as con:
        cur = con.execute(
            """
            SELECT value
            FROM economic_indicators
            WHERE indicator_name = ? AND year = ?;
            """,
            (indicator_name, year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Indicator '{indicator_name}' for year {year} not found.")
    return float(row[0])


def list_financing_events_for_year(year: int) -> List[Dict[str, Any]]:
    """Return company financing events for a given year (noise tool)."""
    with _connect() as con:
        cur = con.execute(
            """
            SELECT event_id, event_date, event_type, amount_millions
            FROM financing_events
            WHERE event_date LIKE ? || '%'
            ORDER BY event_date;
            """,
            (year,),
        )
        return _rows_to_dicts(cur.fetchall())

###############################################################################
# The __all__ export ensures that the evaluation harness or an agent that
# does wildcard imports only sees *official* tools, not helpers.
###############################################################################
__all__ = [
    # Main, task-relevant tools
    "list_legislative_acts",
    "list_provisions_for_act",
    "list_bonus_depreciation_years_for_provision",
    "get_bonus_depreciation_rate",
    # Distraction utilities
    "get_economic_indicator",
    "list_financing_events_for_year",
]