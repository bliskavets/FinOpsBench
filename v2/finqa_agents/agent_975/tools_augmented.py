"""tools_augmented.py
-------------------------------------------------
A richer toolbox that sits on top of the *augmented* SQLite schema produced by
`synthetic_db_generator_augmented.py` (see step-5).  The idea is to expose
multiple granular entry-points – some essential for the task and others added
as plausible distractions – so that an agent must craft a reasoning chain
spanning more than one invocation to ultimately compute the cash out-flow for
October-2018 share repurchases.

Only **high-level** abstractions are exposed; raw SQL access is impossible for
an agent.  Each function opens a *fresh* connection, fetches the requested
information and closes the connection right away.
"""
from __future__ import annotations

import sqlite3
from typing import List, Tuple, Dict

_DB_PATH = "synthetic_finance.db"  # default location used by the augmented DB

###############################################################################
# Internal helpers – *not* exposed via __all__
###############################################################################

def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetch_single(query: str, params: tuple = ()) -> any:
    rows = _fetch_all(query, params)
    if not rows:
        raise ValueError("No data returned for query")
    return rows[0][0]

###############################################################################
# Public tools
###############################################################################

def list_share_programs() -> List[str]:
    """Return the *names* of all share-repurchase programmes authorised by the
    board (e.g. ["2018 Share Repurchase Authorisation"])."""
    rows = _fetch_all("SELECT name FROM share_programs ORDER BY id;")
    return [r[0] for r in rows]


def get_program_global_limit(program_name: str) -> float:
    """Return the USD notional limit that the board authorised for the specified
    share-repurchase programme.  Mainly serves as a *red-herring* for the task
    at hand but could be useful in other questions."""
    return float(
        _fetch_single(
            "SELECT global_limit FROM share_programs WHERE name = ?;", (program_name,)
        )
    )


def get_periods_for_program(program_name: str) -> List[str]:
    """List all accounting periods that belong to a given programme
    (e.g. ["October 2018", "November 2018", ...])."""
    rows = _fetch_all(
        """
        SELECT p.period_label
        FROM periods p
        JOIN share_programs sp ON sp.id = p.program_id
        WHERE sp.name = ?
        ORDER BY p.id;
        """,
        (program_name,),
    )
    return [r[0] for r in rows]


def list_available_periods() -> List[str]:
    """Shorthand to list *all* periods across every share-repurchase programme."""
    rows = _fetch_all("SELECT period_label FROM periods ORDER BY id;")
    return [r[0] for r in rows]


def get_transaction_details(period_label: str) -> List[Dict[str, float]]:
    """Return *all* individual repurchase transactions executed in the specified
    accounting period.  Each element is a dict with keys::

        {
            "shares": <int>,           # number of shares bought in that trade
            "price_per_share": <float> # USD
        }

    Example output for a synthetic period::

        [
            {"shares": 123_456, "price_per_share": 65.98},
            {"shares":  88_000, "price_per_share": 67.10},
            ...
        ]
    """
    rows = _fetch_all(
        """
        SELECT rt.shares, rt.price_per_share
        FROM repurchase_transactions rt
        JOIN periods p ON p.id = rt.period_id
        WHERE p.period_label = ?
        ORDER BY rt.id;
        """,
        (period_label,),
    )
    return [
        {"shares": int(r[0]), "price_per_share": float(r[1])}
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Distraction utilities – *look tempting but are irrelevant* to the main task
# ---------------------------------------------------------------------------

def list_dividend_declarations() -> List[Tuple[str, float]]:
    """Return a list of tuples ``(declaration_date, amount_per_share)`` for all
    cash dividends declared by the company."""
    return _fetch_all(
        "SELECT declaration_date, amount_per_share FROM dividend_history ORDER BY id;"
    )


def get_stock_split_ratio(split_date: str) -> float:
    """Return the split ratio (e.g. 2.0 for a 2-for-1 split) that became
    effective on *split_date*."""
    return float(
        _fetch_single("SELECT ratio FROM stock_splits WHERE split_date = ?;", (split_date,))
    )

###############################################################################
# Re-export
###############################################################################

__all__ = [
    "list_share_programs",
    "get_program_global_limit",
    "get_periods_for_program",
    "list_available_periods",
    "get_transaction_details",
    # distractions
    "list_dividend_declarations",
    "get_stock_split_ratio",
]