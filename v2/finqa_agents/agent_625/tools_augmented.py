"""tools_augmented.py – higher-level helper functions ("tools") that an
agent can invoke while reasoning over the *augmented* synthetic finance
SQLite database produced by `synthetic_db_generator_augmented.py`.

Compared with the minimal tool-set (`tools.py`) the API here is intentionally
more granular so that solving the task requires **multiple hops** – e.g. an
agent has first to translate the human-readable *category name* into its DB
primary-key, then do the same for the date, and *finally* fetch the numeric
fields that must be combined to obtain the unrealised gain / loss.

A few extra utilities (FX rates, portfolio-wide aggregates, etc.) act as
potential distractions: they may look useful at first glance but are not
required to answer the target question.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple, Union

###############################################################################
# Internal helpers (not part of the public tool API)                          #
###############################################################################

_DB_PATH = "synthetic_finance.db"


def _run_scalar(query: str, params: Tuple[Union[str, int], ...]) -> Union[int, float, str]:
    """Execute *query* expecting exactly one row / one column to be returned."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data for SQL: {query} {params}")
        return row[0]


def _run_vector(query: str, params: Tuple[Union[str, int], ...] = ()) -> List[Tuple]:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return list(cur.fetchall())

###############################################################################
# Public – category related                                                   #
###############################################################################


def list_all_security_categories() -> List[str]:
    """Return all distinct investment-security categories (by *name*, sorted)."""
    rows = _run_vector("SELECT name FROM categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Translate a human-readable *category_name* into its integer primary key."""
    return int(_run_scalar("SELECT id FROM categories WHERE name = ?;", (category_name,)))

###############################################################################
# Public – balance-sheet date related                                         #
###############################################################################


def list_all_balance_sheet_dates() -> List[str]:
    """Return every balance-sheet date present in the database (ISO YYYY-MM-DD)."""
    rows = _run_vector("SELECT bs_date FROM balance_sheet_dates ORDER BY bs_date ASC;")
    return [r[0] for r in rows]


def get_balance_sheet_date_id(bs_date: str) -> int:
    """Return the primary-key id for a given *bs_date* (ISO string)."""
    return int(_run_scalar("SELECT id FROM balance_sheet_dates WHERE bs_date = ?;", (bs_date,)))

###############################################################################
# Public – numeric facts (granular)                                           #
###############################################################################


def get_security_cost_by_ids(category_id: int, date_id: int) -> int:
    """Fetch the amortised *cost* (integer dollars) for the intersection of
    *category_id* × *date_id*.  Raises if the pair does not exist."""
    return int(
        _run_scalar(
            """
            SELECT cost FROM securities_data
             WHERE category_id = ? AND date_id = ?;
            """,
            (category_id, date_id),
        )
    )


def get_security_market_value_by_ids(category_id: int, date_id: int) -> int:
    """Fetch the fair *market value* (integer dollars) for the given
    *category_id* × *date_id*."""
    return int(
        _run_scalar(
            "SELECT market_value FROM securities_data WHERE category_id = ? AND date_id = ?;",
            (category_id, date_id),
        )
    )

###############################################################################
# Convenience wrappers (one less hop – may still be useful)                   #
###############################################################################

def get_security_cost(category_name: str, bs_date: str) -> int:
    """Same as get_security_cost_by_ids() but accepts human-readable *names*."""
    cid = get_category_id(category_name)
    did = get_balance_sheet_date_id(bs_date)
    return get_security_cost_by_ids(cid, did)


def get_security_market_value(category_name: str, bs_date: str) -> int:
    cid = get_category_id(category_name)
    did = get_balance_sheet_date_id(bs_date)
    return get_security_market_value_by_ids(cid, did)

###############################################################################
# Distraction / *not* necessary for the target answer                         #
###############################################################################


def get_fx_rate(currency: str, as_of: str) -> float:
    """Return the synthetic FX rate (currency → USD) for the given date.
    Absolutely irrelevant to the unrealised-gain question but can lure an
    inattentive agent.
    """
    return float(
        _run_scalar(
            "SELECT rate_to_usd FROM fx_rates WHERE currency = ? AND as_of = ?;",
            (currency.upper(), as_of),
        )
    )


def portfolio_total_cost(category_name: str) -> int:
    """(Distractor) Sum *cost* across **all** dates for the given category."""
    return int(
        _run_scalar(
            """
            SELECT SUM(cost) FROM securities_data
             WHERE category_id = (SELECT id FROM categories WHERE name = ?);
            """,
            (category_name,),
        )
    )


def compute_held_to_maturity_unrealised(bs_date: str) -> int:
    """(Distractor) Return cost – market_value for the held-to-maturity portfolio
    on the specified date."""
    cid = get_category_id("held-to-maturity")
    did = get_balance_sheet_date_id(bs_date)
    cost = get_security_cost_by_ids(cid, did)
    mkt = get_security_market_value_by_ids(cid, did)
    return cost - mkt
