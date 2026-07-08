"""
Tools – Augmented layer
=======================
This module exposes a **richer** set of tools that sit on top of the augmented
SQLite database produced by `synthetic_db_generator_augmented.py`.

The design goals are two-fold:
1. Provide *just enough* capability for an agent (or a hand-written plan) to
   derive the correct answer to the benchmark question.
2. Add several additional – but ultimately useless – endpoints that may act as
   distractors for less disciplined agents.

The only persistent artefact this module relies on is the SQLite file called
`synthetic_finance.db`, expected to live in the same directory as this
`tools_augmented.py` file.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

###############################################################################
# Low-level helper – read-only connection factory
###############################################################################

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _ro_conn() -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* SQLite connection to the local synthetic DB."""
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


###############################################################################
# Core information-retrieval tools (genuinely useful for the task)
###############################################################################


def list_all_companies() -> List[Dict[str, Any]]:
    """Return a list of dicts, one per company, each carrying `company_id`,
    `name` and `ticker` keys.  Useful for discovering identifiers that other
    tools expect.
    """
    with _ro_conn() as conn:
        cur = conn.execute("SELECT company_id, name, ticker FROM companies ORDER BY name;")
        return [
            {"company_id": int(cid), "name": str(name), "ticker": str(ticker)}
            for cid, name, ticker in cur.fetchall()
        ]


def get_company_id_by_name(company_name: str) -> Optional[int]:
    """Given the *exact* `company_name`, return its numeric `company_id` or
    `None` if not found."""
    with _ro_conn() as conn:
        cur = conn.execute(
            "SELECT company_id FROM companies WHERE name = ? COLLATE NOCASE;",
            (company_name.strip(),),
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])


def get_total_dividends_paid(company_id: int, fiscal_year: int, *, currency: str = "USD") -> Optional[float]:
    """Fetch *total* cash dividends **paid** (in millions) by the specified
    company and fiscal year.  The optional `currency` parameter restricts the
    lookup – rows with mismatching currency are ignored.
    """
    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT total_paid_million
              FROM dividend_payments
             WHERE company_id = ?
               AND fiscal_year  = ?
               AND currency    = ?;
            """,
            (company_id, fiscal_year, currency),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])


def get_quarterly_dividends_per_share(company_id: int, fiscal_year: int, *, currency: str = "USD") -> List[Tuple[int, float]]:
    """Return a list of `(quarter, per_share_amount)` tuples (sorted ascending
    by quarter) for all dividend **declarations** of the given company during
    `fiscal_year`.  Only rows whose `currency` matches are considered.
    """
    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT quarter, dividend_per_share
              FROM dividend_declarations
             WHERE company_id = ?
               AND fiscal_year  = ?
               AND currency     = ?
          ORDER BY quarter ASC;
            """,
            (company_id, fiscal_year, currency),
        )
        return [(int(qtr), float(amt)) for qtr, amt in cur.fetchall()]


###############################################################################
# Convenience / derived-data tools (could shorten reasoning, but optional)
###############################################################################


def aggregate_dividend_per_share(company_id: int, fiscal_year: int, *, currency: str = "USD") -> Optional[float]:
    """Return the *year-total* per-share dividend (sum of the four quarters).
    Returns `None` if no declarations are found.
    """
    qtrs = get_quarterly_dividends_per_share(company_id, fiscal_year, currency=currency)
    if not qtrs:
        return None
    return sum(per_share for _q, per_share in qtrs)


###############################################################################
# Distractor tools – not needed for the benchmark’s correct plan
###############################################################################


def get_share_repurchases(company_id: int, fiscal_year: int) -> Optional[float]:
    """Return the amount spent on share repurchases (in millions) for the given
    `company_id` and `fiscal_year`, or `None` if the row does not exist."""
    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT amount_million
              FROM share_repurchases
             WHERE company_id = ? AND fiscal_year = ?;
            """,
            (company_id, fiscal_year),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])


def get_recent_stock_price(company_id: int, trade_date: str) -> Optional[float]:
    """Return the closing stock price for `company_id` on `trade_date`
    (`YYYY-MM-DD`), or `None` if not available."""
    with _ro_conn() as conn:
        cur = conn.execute(
            """
            SELECT close_price
              FROM stock_prices_daily
             WHERE company_id = ? AND trade_date = ?;
            """,
            (company_id, trade_date),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])


###############################################################################
# Public export list – what an agent sees when doing `from tools_augmented import *`
###############################################################################

__all__ = [
    # discovery helpers
    "list_all_companies",
    "get_company_id_by_name",
    # core data endpoints (useful)
    "get_total_dividends_paid",
    "get_quarterly_dividends_per_share",
    "aggregate_dividend_per_share",
    # distractors
    "get_share_repurchases",
    "get_recent_stock_price",
]
