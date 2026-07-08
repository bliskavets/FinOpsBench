"""tools_augmented.py
=================================
Higher-complexity tool layer that sits on top of the *augmented* synthetic
SQLite database generated via `synthetic_db_generator_augmented.py`.

The API is intentionally split so that an agent has to chain multiple tool
invocations to arrive at the grant-date fair value it needs.  For example, to
obtain the 2018 PSU fair value an agent might perform the following steps:

1. fy_id  = get_fiscal_year_id(2018)
2. gt_id  = get_grant_type_id("PSU")
3. value  = fetch_grant_fair_value(fy_id, gt_id)
4. Repeat for 2017, then use `calculate_percentage_change(...)`.

Several auxiliary / distractor tools are provided so that the correct solution
path is non-obvious.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Any, Union

# ---------------------------------------------------------------------------
# Configuration – single, fixed location for the SQLite DB
# ---------------------------------------------------------------------------
DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper utilities (NOT exposed to the agent directly)
# ---------------------------------------------------------------------------

def _ensure_db_exists() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite DB at '{DB_PATH}'. Run the corresponding "
            "synthetic_db_generator_augmented.py first."
        )


def _query_single(sql: str, params: Tuple[Any, ...]) -> Any:
    """Execute *sql* and return the first column of the first row."""
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data returned for params={params!r}")
        return row[0]


def _query_all(sql: str, params: Tuple[Any, ...] = tuple()) -> List[Tuple[Any, ...]]:
    """Return *all* rows for the supplied query."""
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools – these are the ONLY entry-points visible to the agent
# ---------------------------------------------------------------------------


def list_available_grant_types() -> List[str]:
    """Return a list of all grant-type codes in the database (e.g. ["PSU", "RSU", ...])."""
    rows = _query_all("SELECT code FROM grant_types ORDER BY code;")
    return [r[0] for r in rows]


def get_grant_type_id(grant_code: str) -> int:
    """Translate *grant_code* (e.g. "PSU") into its internal surrogate ID."""
    sql = "SELECT id FROM grant_types WHERE code = ?;"
    return int(_query_single(sql, (grant_code,)))


def get_fiscal_year_id(year: Union[int, str]) -> int:
    """Return the internal fiscal_years.id corresponding to *year*."""
    sql = "SELECT id FROM fiscal_years WHERE year = ?;"
    return int(_query_single(sql, (int(year),)))


def fetch_grant_fair_value(fiscal_year_id: int, grant_type_id: int) -> float:
    """Return the grant-date fair value (USD) for the given compound key.

    Parameters
    ----------
    fiscal_year_id : int
        Primary-key of the desired fiscal year (see `get_fiscal_year_id`).
    grant_type_id : int
        Primary-key of the grant type (see `get_grant_type_id`).
    """
    sql = (
        "SELECT fair_value FROM grant_fair_values "
        "WHERE fiscal_year_id = ? AND grant_type_id = ?;"
    )
    return float(_query_single(sql, (fiscal_year_id, grant_type_id)))

# ---------------------------------------------------------------------------
# Convenience math utilities (pure Python – no DB access)
# ---------------------------------------------------------------------------

def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Return the % change from *old_value* to *new_value* (positive = increase)."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# Distractor tools – exposed but **not** required for the benchmark answer
# ---------------------------------------------------------------------------

def get_expected_volatility(year: Union[int, str]) -> float:
    """Return the expected stock-price volatility assumption for *year* (percent)."""
    sql = (
        "SELECT a.expected_volatility "
        "FROM assumptions a JOIN fiscal_years fy ON a.fiscal_year_id = fy.id "
        "WHERE fy.year = ?;"
    )
    return float(_query_single(sql, (int(year),)))


def get_risk_free_rate(year: Union[int, str]) -> float:
    """Return the risk-free interest rate assumption for *year* (percent)."""
    sql = (
        "SELECT a.risk_free_interest_rate "
        "FROM assumptions a JOIN fiscal_years fy ON a.fiscal_year_id = fy.id "
        "WHERE fy.year = ?;"
    )
    return float(_query_single(sql, (int(year),)))
