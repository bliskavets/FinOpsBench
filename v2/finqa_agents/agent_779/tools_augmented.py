"""tools_augmented.py – Abstractions over the *augmented* synthetic_finance.db

Only the functions defined here will be visible to an LLM-based agent.  We purposefully
expose a minimal yet sufficient set of read-only helpers so that an agent must perform
multi-step reasoning while being free to get distracted by less relevant utilities.

The functions are deliberately granular – e.g. an agent first has to discover the most
recent report date and only afterwards retrieve the cumulative return for that date.
This enforces at least a two-hop reasoning chain.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple, Union

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to agents)
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _connect() -> sqlite3.Connection:
    """Return a sqlite connection to the augmented synthetic DB (row factory = Row)."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic database not found at {_DB_PATH}. Did you run the generator?"
        )
    con = sqlite3.connect(str(_DB_PATH))
    con.row_factory = sqlite3.Row
    return con


# ---------------------------------------------------------------------------
# Public TOOLS  ----------------------------------------------------------------
# ---------------------------------------------------------------------------


def list_all_companies() -> List[str]:
    """Return all company / index names contained in the database sorted alphabetically."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute("SELECT company_name FROM companies ORDER BY company_name;")
        return [row[0] for row in cur.fetchall()]


def get_company_sector(company_name: str) -> Optional[str]:
    """Return the sector name for the given company (or None if not found)."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT s.sector_name
            FROM companies c JOIN sectors s ON s.sector_id = c.sector_id
            WHERE LOWER(c.company_name) = LOWER(?);
            """,
            (company_name,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def is_index(company_name: str) -> Optional[bool]:
    """Return True/False if the entity is an index, or None if the company is missing."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            "SELECT is_index FROM companies WHERE LOWER(company_name)=LOWER(?);",
            (company_name,),
        )
        row = cur.fetchone()
        return bool(row[0]) if row else None


def get_all_quarterly_report_dates(company_name: Optional[str] = None) -> List[str]:
    """
    Fetch every distinct *quarter-end* report date stored in the cumulative_returns table.

    If ``company_name`` is provided, the list is restricted to that company / index.
    The dates are returned **unsorted** on purpose – the agent has to determine the
    ordering logic itself.
    """
    with _connect() as con:
        cur = con.cursor()
        if company_name is None:
            cur.execute("SELECT DISTINCT report_date FROM cumulative_returns;")
        else:
            cur.execute(
                """
                SELECT DISTINCT cr.report_date
                FROM cumulative_returns cr
                JOIN companies c ON c.company_id = cr.company_id
                WHERE LOWER(c.company_name)=LOWER(?);
                """,
                (company_name,),
            )
        return [row[0] for row in cur.fetchall()]


def get_cumulative_return(company_name: str, report_date: str) -> Union[float, None]:
    """Return the cumulative total return for *company_name* on *report_date* (or None)."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT cr.cumulative_return
            FROM cumulative_returns cr
            JOIN companies c ON c.company_id = cr.company_id
            WHERE LOWER(c.company_name)=LOWER(?) AND cr.report_date = ?;
            """,
            (company_name, report_date),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None


def get_closing_price(company_name: str, price_date: str) -> Optional[float]:
    """Return daily closing price (noise tool – not needed for the core answer)."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT ph.closing_price
            FROM price_history ph
            JOIN companies c ON c.company_id = ph.company_id
            WHERE LOWER(c.company_name)=LOWER(?) AND ph.price_date = ?;
            """,
            (company_name, price_date),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None


def get_dividend(company_name: str, dividend_date: str) -> Optional[float]:
    """Return the dividend amount (noise tool).  Mostly zeros for indices."""
    with _connect() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT d.dividend_amount
            FROM dividends d
            JOIN companies c ON c.company_id = d.company_id
            WHERE LOWER(c.company_name)=LOWER(?) AND d.dividend_date = ?;
            """,
            (company_name, dividend_date),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None

# ---------------------------------------------------------------------------
# The list of symbols to expose when using `from tools_augmented import *`
# ---------------------------------------------------------------------------

__all__ = [
    "list_all_companies",
    "get_company_sector",
    "is_index",
    "get_all_quarterly_report_dates",
    "get_cumulative_return",
    "get_closing_price",
    "get_dividend",
]