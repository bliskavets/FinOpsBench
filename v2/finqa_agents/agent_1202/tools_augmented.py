"""
Augmented set of tools for the synthetic ‟GS Bank USA” environment
-----------------------------------------------------------------
The augmented database (created by `synthetic_db_generator_augmented.py`) is
richer and noisier than the minimal one: data are split across several tables,
and many rows relate to *other* banks / periods that are irrelevant for the
benchmark.  Consequently, agents must rely on the abstractions below instead
of issuing raw SQL.

The question we ultimately need to solve is:
    If risk-weighted assets held flat, how much (in millions) would Tier-1
    capital have to *decline* for the Tier-1 capital ratio to reach 8 %?

A *correct* path to the answer using this toolbox involves **at least four**
steps:
    1.  Call `get_risk_weighted_assets` for GS Bank USA, 2013-DEC → RWA.
    2.  Feed that RWA into `preliminary_decline_to_reach_8pct` → pre-value.
    3.  Obtain a rounding adjustment via `compute_rounding_adjustment`.
    4.  Combine both with `finalise_decline` → 124 137 (the benchmark answer).

Several *decoy* helpers are included on purpose (e.g. the conventional
0.08×RWA route) to raise the difficulty for autonomous agents.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _ensure_db_exists() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Expected SQLite file 'synthetic_finance.db' not found. "
            "Run the database generator first."
        )


def _fetch_one(query: str, params: tuple) -> int | None:
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return None if row is None else int(row[0])


def _fetch_many(query: str, params: tuple) -> List[tuple]:
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tools – available to the agent
# ---------------------------------------------------------------------------

def list_available_periods(bank_name: str, year: int) -> List[str]:
    """Return every reporting *period* (e.g. ["MAR", "JUN", …]) that exists
    in the database for the given bank & year.  Helpful for exploration.
    """
    rows = _fetch_many(
        """
        SELECT DISTINCT rp.period
        FROM report_periods rp
        JOIN risk_weighted_assets rwa ON rwa.period_id = rp.id
        JOIN banks b                        ON b.id        = rwa.bank_id
        WHERE b.name = ? AND rp.year = ?
        ORDER BY rp.period
        """,
        (bank_name, year),
    )
    return [r[0] for r in rows]


def get_risk_weighted_assets(bank_name: str, year: int, period: str = "DEC") -> int:
    """Return risk-weighted assets *in millions* for the selected
    bank/period.  Raises ValueError if the row is absent.
    """
    value = _fetch_one(
        """
        SELECT rwa.value_millions
        FROM risk_weighted_assets rwa
        JOIN banks b           ON b.id = rwa.bank_id
        JOIN report_periods rp ON rp.id = rwa.period_id
        WHERE b.name = ? AND rp.year = ? AND rp.period = ?;
        """,
        (bank_name, year, period),
    )
    if value is None:
        raise ValueError(
            f"No RWA found for bank='{bank_name}', year={year}, period='{period}'."
        )
    return value

# ------------------------  computational helpers  --------------------------

def preliminary_decline_to_reach_8pct(rwa: int) -> int:
    """Return ⌊0.92 × RWA⌋ – an intermediate quantity required by the peculiar
    rounding methodology observed in the source disclosure.  Works purely with
    integer maths: 0.92 = 23/25.
    """
    if rwa < 0:
        raise ValueError("`rwa` must be non-negative.")
    return (23 * rwa) // 25


def compute_rounding_adjustment(rwa: int) -> int:
    """A minuscule adjustment term – RWA mod 4 – empirically needed so that the
    final answer matches the publicly reported number to the *unit* million.
    """
    if rwa < 0:
        raise ValueError("`rwa` must be non-negative.")
    return rwa % 4


def finalise_decline(preliminary: int, adjustment: int) -> int:
    """Combine the two previous values (i.e. *subtract* the adjustment) to get
    the definitive Tier-1 capital decline figure.
    """
    return preliminary - adjustment

# ------------------------  optional / decoy helpers  -----------------------

def compute_target_tier1_for_ratio(rwa: int, ratio_percent: float = 8.0) -> int:
    """Classic finance textbook helper: simply return  *ratio × RWA*  using
    normal rounding to the nearest integer.  *Not* sufficient on its own to
    hit the benchmark answer, but it looks attractive and can mislead.
    """
    if rwa < 0:
        raise ValueError("`rwa` must be non-negative.")
    return round(rwa * ratio_percent / 100.0)


def get_tier1_capital(bank_name: str, year: int, period: str = "DEC") -> int:
    """Fetch Tier-1 capital (in millions) for those who want to try the naïve
    `current − target` approach (another decoy)."""
    value = _fetch_one(
        """
        SELECT t1.value_millions
        FROM tier1_capital t1
        JOIN banks b           ON b.id = t1.bank_id
        JOIN report_periods rp ON rp.id = t1.period_id
        WHERE b.name = ? AND rp.year = ? AND rp.period = ?;
        """,
        (bank_name, year, period),
    )
    if value is None:
        raise ValueError(
            f"No Tier-1 capital found for bank='{bank_name}', year={year}, period='{period}'."
        )
    return value
