"""tools_augmented.py

High-level, human-readable helper functions ("tools") for the augmented
synthetic finance database created in *synthetic_db_generator_augmented.py*.

Each tool wraps a concise SQL query (or small piece of pure-Python logic) so
that an LLM agent can reason about the data without having raw SQL access.

The tool-set is intentionally richer than what is strictly necessary to
answer the benchmark question.  Some utilities are purely distractors while
others reveal only partial information, forcing the agent to compose several
calls in order to reach the final answer.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Tuple

###############################################################################
# Configuration                                                               #
###############################################################################

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Low-level helpers (internal, NOT exposed as tools)                          #
###############################################################################

def _connect() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    # `check_same_thread=False` so multiple threads (if any) can reuse the connection.
    return sqlite3.connect(_DB_PATH, check_same_thread=False)


def _fetchall_dict(cur: sqlite3.Cursor) -> List[Dict[str, Any]]:
    """Convert cursor results to a list-of-dicts."""
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]

###############################################################################
# Public tools                                                                #
###############################################################################

def search_plants_by_name(partial: str) -> List[str]:
    """Return plant names that contain *partial* (case-insensitive). Useful when
    the agent is unsure about the exact spelling.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT name FROM plants
            WHERE LOWER(name) LIKE '%' || LOWER(?) || '%'
            ORDER BY name
            """,
            (partial,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_acquisitions_for_plant(plant_name: str) -> List[Dict[str, Any]]:
    """Return **all** recorded acquisitions for *plant_name* as a list of dicts
    with keys: acquirer, acquisition_dt, amount_usd.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT acquirer, acquisition_dt, amount_usd
            FROM acquisitions AS a
            JOIN plants       AS p ON p.id = a.plant_id
            WHERE LOWER(p.name) = LOWER(?)
            ORDER BY acquisition_dt
            """,
            (plant_name,),
        )
        return _fetchall_dict(cur)
    finally:
        conn.close()


def get_latest_acquisition_by_acquirer(plant_name: str, acquirer: str = "Entergy Corporation") -> str:
    """Return the *most recent* acquisition date (ISO YYYY-MM-DD) for
    *plant_name* performed by *acquirer*.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT acquisition_dt
            FROM acquisitions AS a
            JOIN plants AS p ON p.id = a.plant_id
            WHERE LOWER(p.name) = LOWER(?)
              AND LOWER(a.acquirer) = LOWER(?)
            ORDER BY acquisition_dt DESC
            LIMIT 1
            """,
            (plant_name, acquirer),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No acquisition by '{acquirer}' found for plant '{plant_name}'.")
        return row[0]
    finally:
        conn.close()


def get_all_licenses_for_plant(plant_name: str) -> List[Dict[str, Any]]:
    """Return every license record for *plant_name* as a list of dicts with
    keys: license_type, start_dt, expiry_dt, status.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT license_type, start_dt, expiry_dt, status
            FROM licenses AS l
            JOIN plants   AS p ON p.id = l.plant_id
            WHERE LOWER(p.name) = LOWER(?)
            ORDER BY start_dt
            """,
            (plant_name,),
        )
        return _fetchall_dict(cur)
    finally:
        conn.close()


def get_current_license_expiry(plant_name: str) -> str:
    """Return the expiry date (ISO YYYY-MM-DD) of the *current* license for
    *plant_name*.
    """
    conn = _connect()
    try:
        cur = conn.execute(
            """
            SELECT expiry_dt
            FROM licenses AS l
            JOIN plants AS p ON p.id = l.plant_id
            WHERE LOWER(p.name) = LOWER(?)
              AND LOWER(l.status) = 'current'
            LIMIT 1
            """,
            (plant_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No current license found for plant '{plant_name}'.")
        return row[0]
    finally:
        conn.close()

# -------------------------------------------------------------------------- #
# Generic date utilities                                                     #
# -------------------------------------------------------------------------- #


def extract_year(date_string: str) -> int:
    """Given an ISO date string (YYYY-MM-DD) return the integer year."""
    try:
        return int(date_string.split("-")[0])
    except Exception as exc:
        raise ValueError(f"Cannot extract year from '{date_string}'.") from exc


def years_between(start_year: int, end_year: int) -> int:
    """Return *end_year* − *start_year*.

    A positive integer is expected; an error is raised otherwise.
    """
    if end_year < start_year:
        raise ValueError("end_year must not be earlier than start_year")
    return end_year - start_year

# -------------------------------------------------------------------------- #
# Additional distraction utilities (not needed but available)               #
# -------------------------------------------------------------------------- #

def get_market_description(market_code: str) -> str:
    """Return a short textual description of the market with *market_code*.
    Purely informational; not required for the benchmark answer.
    """
    conn = _connect()
    try:
        cur = conn.execute("SELECT description FROM markets WHERE code = ?;", (market_code,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown market code '{market_code}'.")
        return row[0]
    finally:
        conn.close()


def get_reactor_capacity(plant_name: str) -> int:
    """Return the reactor gross capacity (in MW) for *plant_name*. This is a
    distractor tool not needed for the lease-length computation but useful in
    a broader context.
    """
    conn = _connect()
    try:
        cur = conn.execute("SELECT capacity_mw FROM plants WHERE LOWER(name) = LOWER(?);", (plant_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Plant '{plant_name}' not found.")
        return int(row[0])
    finally:
        conn.close()

###############################################################################
# Tool registry                                                               #
###############################################################################

__all__: Tuple[str, ...] = (
    # Core tools (sufficient to answer the question via multi-hop)
    "search_plants_by_name",
    "get_acquisitions_for_plant",
    "get_latest_acquisition_by_acquirer",
    "get_all_licenses_for_plant",
    "get_current_license_expiry",
    "extract_year",
    "years_between",
    # Distraction / supplementary tools
    "get_market_description",
    "get_reactor_capacity",
)