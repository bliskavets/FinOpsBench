#!/usr/bin/env python3
"""
tools_augmented.py
~~~~~~~~~~~~~~~~~~
Higher-level helper functions ("tools") that expose a *limited* and *fragmented*
view of the augmented synthetic finance database created by
``synthetic_db_generator_augmented.py``.

The abstraction intentionally forces an agent to perform several hops in order
to obtain the information needed for the task.  No tool reveals the answer
directly.  Instead, the agent must:

1. Identify the snapshot (year + measurement) it is interested in.
2. Access individual portfolio *components* (e.g. "AFS", "Trading", "HTM").
3. Convert the raw figure – expressed in **millions** of USD – to **billions**
   via the separate unit-conversion utility.
4. Combine several component amounts arithmetically on its own scratch-pad.

A few deliberately *irrelevant* tools are also provided to increase the search
space (e.g. currency-rate lookup).

All database access is performed via short-lived read-only SQLite connections
so that each call is side-effect free.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

# By default the DB is created under this name by the generator script
DB_PATH = Path("synthetic_finance.db").resolve()

# ---------------------------------------------------------------------------
# Low-level helper (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _query_single_value(sql: str, params: tuple) -> float:
    """Execute *sql* expecting exactly one row / one column and return it as float."""
    conn = sqlite3.connect(str(DB_PATH))
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return float(row[0])
    finally:
        conn.close()


def _query_single_int(sql: str, params: tuple) -> int:
    conn = sqlite3.connect(str(DB_PATH))
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return int(row[0])
    finally:
        conn.close()


def _query_list(sql: str, params: tuple) -> List[str]:
    conn = sqlite3.connect(str(DB_PATH))
    try:
        cur = conn.execute(sql, params)
        return [str(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tool set
# ---------------------------------------------------------------------------


def fetch_snapshot_id(year: int, measurement: str) -> int:
    """Return the *snapshot_id* that corresponds to the given year & measurement.

    Parameters
    ----------
    year : int
        Calendar year, e.g. ``2013``.
    measurement : str
        Snapshot qualifier, typically ``"period_end"`` or ``"average"``.
    """
    sql = (
        "SELECT snapshot_id FROM portfolio_snapshots "
        "WHERE year = ? AND measurement = ?"
    )
    return _query_single_int(sql, (year, measurement))


def list_asset_classes(snapshot_id: int) -> List[str]:
    """Return **all** asset-class labels that exist under the given snapshot."""
    sql = (
        "SELECT DISTINCT asset_class FROM portfolio_components "
        "WHERE snapshot_id = ?"
    )
    return _query_list(sql, (snapshot_id,))


def fetch_component_amount(snapshot_id: int, asset_class: str) -> float:
    """Return the *amount* (in millions USD) for a single asset class.

    If the asset class does not exist for the snapshot, a ``ValueError`` is
    raised so that the agent learns the distinction.
    """
    sql = (
        "SELECT amount_millions FROM portfolio_components "
        "WHERE snapshot_id = ? AND asset_class = ?"
    )
    return _query_single_value(sql, (snapshot_id, asset_class))


def convert_unit(amount: float, *, from_unit: str, to_unit: str) -> float:
    """Convert *amount* between measurement units using the DB conversion table.

    Example
    -------
    >>> convert_unit(347_562, from_unit="millions", to_unit="billions")
    347.562
    """
    if from_unit == to_unit:
        return amount  # trivial case

    sql = (
        "SELECT factor FROM unit_conversions WHERE from_unit = ? AND to_unit = ?"
    )
    factor = _query_single_value(sql, (from_unit, to_unit))
    return amount * factor

# ---------------------------------------------------------------------------
# Distraction / decoy utilities (unlikely to be useful for the correct plan)
# ---------------------------------------------------------------------------

def fetch_currency_rate(date_iso: str, currency: str = "EUR") -> float:
    """Return the USD exchange rate for *currency* on *date* (noise tool)."""
    sql = (
        "SELECT usd_rate FROM currency_rates WHERE date = ? AND currency = ?"
    )
    return _query_single_value(sql, (date_iso, currency))
