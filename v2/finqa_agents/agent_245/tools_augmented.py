"""tools_augmented.py

A collection of **atomic** helper functions that give controlled read-access to
`synthetic_finance.db` built by `synthetic_db_generator_augmented.py`.

Every function is intentionally very granular so that an agent has to call
several of them (multi-hop reasoning) to arrive at the final answer.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# Location of the database – it is created in the same directory as this file
_DB_PATH: Path = Path(__file__).with_name("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic database."""
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Calendar-period related tools
# ---------------------------------------------------------------------------

def list_period_ids_for_fiscal_year(year: int) -> List[int]:
    """Return the IDs of calendar periods whose fiscal_year equals *year*.

    The IDs are ordered chronologically by their `start_date`.
    """
    sql = (
        "SELECT id FROM calendar_periods "
        "WHERE fiscal_year = ? ORDER BY start_date;"
    )
    with _get_conn() as conn:
        rows = conn.execute(sql, (year,)).fetchall()
    return [row[0] for row in rows]


def get_period_start_date(period_id: int) -> str:
    """Return the start date (YYYY-MM-DD) of the given period."""
    sql = "SELECT start_date FROM calendar_periods WHERE id = ?;"
    with _get_conn() as conn:
        row = conn.execute(sql, (period_id,)).fetchone()
    if row is None:
        raise ValueError(f"No calendar_periods row with id={period_id}")
    return row[0]


# ---------------------------------------------------------------------------
# Programme related tools
# ---------------------------------------------------------------------------

def list_public_program_ids() -> List[int]:
    """Return IDs of *publicly announced* purchase programmes."""
    sql = "SELECT id FROM purchase_programs WHERE publicly_announced = 1;"
    with _get_conn() as conn:
        rows = conn.execute(sql).fetchall()
    return [row[0] for row in rows]


def is_program_public(program_id: int) -> bool:
    """Tell whether the programme with *program_id* is publicly announced (True/False)."""
    sql = "SELECT publicly_announced FROM purchase_programs WHERE id = ?;"
    with _get_conn() as conn:
        row = conn.execute(sql, (program_id,)).fetchone()
    if row is None:
        raise ValueError(f"No purchase_programs row with id={program_id}")
    return bool(row[0])


def get_program_name(program_id: int) -> str:
    """Return the human-readable name of a programme (mostly noise / flavour)."""
    sql = "SELECT name FROM purchase_programs WHERE id = ?;"
    with _get_conn() as conn:
        row = conn.execute(sql, (program_id,)).fetchone()
    if row is None:
        raise ValueError(f"No purchase_programs row with id={program_id}")
    return row[0]


# ---------------------------------------------------------------------------
# Purchase-fact related tools
# ---------------------------------------------------------------------------

def list_purchase_ids_for_period(period_id: int) -> List[int]:
    """Return IDs of *all* purchase records that took place in the given period."""
    sql = "SELECT id FROM purchases WHERE period_id = ?;"
    with _get_conn() as conn:
        rows = conn.execute(sql, (period_id,)).fetchall()
    return [row[0] for row in rows]


def get_purchase_details(purchase_id: int) -> Tuple[int, int, int]:
    """Return a tuple *(period_id, program_id, shares)* for the purchase row.

    It allows an agent to inspect each purchase separately.
    """
    sql = "SELECT period_id, program_id, shares FROM purchases WHERE id = ?;"
    with _get_conn() as conn:
        row = conn.execute(sql, (purchase_id,)).fetchone()
    if row is None:
        raise ValueError(f"No purchases row with id={purchase_id}")
    return tuple(row)  # type: ignore


def get_purchase_price_per_share(purchase_id: int) -> Optional[float]:
    """Return price per share for completeness (not needed for the core question)."""
    sql = "SELECT price_per_sh FROM purchases WHERE id = ?;"
    with _get_conn() as conn:
        row = conn.execute(sql, (purchase_id,)).fetchone()
    if row is None:
        raise ValueError(f"Wrong purchase_id {purchase_id}")
    return row[0]  # may be NULL in DB therefore Optional


# ---------------------------------------------------------------------------
# Convenience aggregation helpers (still require multiple calls to finish)
# ---------------------------------------------------------------------------

def sum_public_shares_in_period(period_id: int) -> int:
    """Return the total shares repurchased *in the specified period* that belong
    to publicly announced programmes. This is a *helper* that can be called in
    one hop but still forces the agent to evaluate period-level aggregates
    before computing the final ratio.
    """
    sql = (
        "SELECT COALESCE(SUM(shares), 0) "
        "FROM purchases "
        "JOIN purchase_programs ON purchases.program_id = purchase_programs.id "
        "WHERE period_id = ? AND publicly_announced = 1;"
    )
    with _get_conn() as conn:
        row = conn.execute(sql, (period_id,)).fetchone()
    return int(row[0])
