"""tools_augmented.py
A richer suite of tools that operate on the *augmented* synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.

Only high-level, business-oriented helpers are exposed – there are **no** raw
SQL helpers so the agent must reason via these abstractions.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Optional

DB_PATH = "synthetic_finance.db"  # same default the generators use

###############################################################################
# Internal helpers (not exposed to the agent)                                 #
###############################################################################

def _connect(db_path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

###############################################################################
# Public tool functions                                                       #
###############################################################################

def list_fund_names_by_type(fund_type: str, db_path: str = DB_PATH) -> List[str]:
    """Return the *names* of all funds whose `fund_type` matches the argument.

    Example:  list_fund_names_by_type("hedge")  -> ["Hedge Master Fund", ...]
    """
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT name
            FROM   funds
            WHERE  LOWER(fund_type) = LOWER(?)
            ORDER BY name COLLATE NOCASE ASC;
            """,
            (fund_type,),
        )
        return [row[0] for row in cur.fetchall()]


def get_fund_annual_redemption_years(fund_name: str, db_path: str = DB_PATH) -> List[int]:
    """Return a sorted list of `year_end` values for which redemptions exist."""
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT r.year_end
            FROM   redemptions r
                   JOIN funds f ON f.id = r.fund_id
            WHERE  f.name = ?
            ORDER BY r.year_end ASC;
            """,
            (fund_name,),
        )
        return [row[0] for row in cur.fetchall()]


def get_fund_redemption_amount_billion(
    fund_name: str, year_end: int, db_path: str = DB_PATH
) -> Optional[float]:
    """Return the amount redeemed *in billions USD* for a given fund/year."""
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT amount_billion
            FROM   redemptions r
                   JOIN funds f ON f.id = r.fund_id
            WHERE  f.name = ? AND r.year_end = ?
            LIMIT 1;
            """,
            (fund_name, year_end),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


def get_fund_latest_redemption(
    fund_name: str, db_path: str = DB_PATH
) -> Optional[Dict[str, float]]:
    """Return {"year_end": int, "amount_billion": float} for the most recent redemption."""
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT r.year_end, r.amount_billion
            FROM   redemptions r
                   JOIN funds f ON f.id = r.fund_id
            WHERE  f.name = ?
            ORDER BY r.year_end DESC
            LIMIT 1;
            """,
            (fund_name,),
        )
        row = cur.fetchone()
        return None if row is None else {"year_end": row[0], "amount_billion": row[1]}


def get_fund_report_dates(fund_name: str, db_path: str = DB_PATH) -> List[str]:
    """Return all report dates (ISO strings) for which holdings exist for *fund_name*."""
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT h.report_date
            FROM   holdings h
                   JOIN funds f ON f.id = h.fund_id
            WHERE  f.name = ?
            ORDER BY h.report_date ASC;
            """,
            (fund_name,),
        )
        return [row[0] for row in cur.fetchall()]


def get_fund_fair_value_million(
    fund_name: str, report_date: str, db_path: str = DB_PATH
) -> Optional[float]:
    """Return the fair value (in *millions* USD) of *fund_name* on *report_date* (YYYY-MM-DD)."""
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT h.fair_value_million
            FROM   holdings h
                   JOIN funds f ON f.id = h.fund_id
            WHERE  f.name = ? AND h.report_date = ?
            LIMIT 1;
            """,
            (fund_name, report_date),
        )
        row = cur.fetchone()
        return None if row is None else row[0]

# --------------------------------------------------------------------------- #
# Convenience numeric converters                                              #
# --------------------------------------------------------------------------- #

def convert_billion_to_million(amount_billion: float) -> float:
    """Convert *billions* USD to *millions* USD (1 B = 1,000 M)."""
    return amount_billion * 1_000


def convert_million_to_billion(amount_million: float) -> float:
    """Convert *millions* USD to *billions* USD."""
    return amount_million / 1_000

# --------------------------------------------------------------------------- #
# Extra (potentially distracting) helpers                                      #
# --------------------------------------------------------------------------- #

def total_fair_value_by_type(fund_type: str, report_date: str, db_path: str = DB_PATH) -> float:
    """Return *aggregate* fair value (millions USD) across *all* funds of a given type.
    This can mislead the agent if it sums multiple hedge funds.
    """
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT SUM(h.fair_value_million) AS total
            FROM   holdings h
                   JOIN funds f ON f.id = h.fund_id
            WHERE  LOWER(f.fund_type) = LOWER(?) AND h.report_date = ?;
            """,
            (fund_type, report_date),
        )
        row = cur.fetchone()
        return 0.0 if row is None or row[0] is None else row[0]


def average_redemption_amount_billion_by_type(
    fund_type: str, db_path: str = DB_PATH
) -> Optional[float]:
    """Return the *average* annual redemption amount (billions) for the given fund type."""
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT AVG(r.amount_billion) AS avg_amt
            FROM   redemptions r
                   JOIN funds f ON f.id = r.fund_id
            WHERE  LOWER(f.fund_type) = LOWER(?);
            """,
            (fund_type,),
        )
        row = cur.fetchone()
        return None if row is None else row[0]

