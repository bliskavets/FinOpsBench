import sqlite3
from pathlib import Path
from typing import List, Optional, Sequence, Union

"""
A richer set of **abstractions** ("tools") for the augmented synthetic finance
SQLite database produced by `synthetic_db_generator_augmented.py`.

These tools deliberately provide information in *small, composable* chunks so an
agent must combine them (multi-hop reasoning) to reach the final answer.

Only a *subset* of these tools is actually necessary for the target question
(percentage of commercial paper attributable to bank subsidiaries on
2010-12-31).  The remainder add plausible yet ultimately irrelevant
capabilities that may serve as distractions for less capable agents.
"""

DB_PATH = Path("synthetic_finance.db")  # hard-coded location used by the generator

###############################################################################
#                              Internal helpers                               #
###############################################################################

def _fetch_one(query: str, params: Sequence[Union[str, int]]) -> Optional[tuple]:
    """Run a query that should return a single row.  Return the row or None."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database '{DB_PATH}' not found. Run synthetic_db_generator_augmented.py first."
        )
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: Sequence[Union[str, int]]) -> list:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database '{DB_PATH}' not found. Run synthetic_db_generator_augmented.py first."
        )
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _get_entity_id(entity_name: str) -> int:
    row = _fetch_one("SELECT id FROM entity_types WHERE name = ?", (entity_name,))
    if row is None:
        raise ValueError(f"Unknown entity type '{entity_name}'.")
    return row[0]


def _get_report_id(report_date: str) -> int:
    row = _fetch_one("SELECT id FROM reports WHERE report_date = ?", (report_date,))
    if row is None:
        raise ValueError(f"No report found for date '{report_date}'.")
    return row[0]

###############################################################################
#                                 Main  tools                                 #
###############################################################################

def get_commercial_paper_amount(report_date: str, entity_name: str) -> float:
    """Return the commercial-paper outstanding (in billions USD) for *one* entity.

    Parameters
    ----------
    report_date : str
        Date in format YYYY-MM-DD, e.g. "2010-12-31".
    entity_name : str
        Name exactly as stored in the DB (e.g. "bank", "non-bank").
    """
    rid = _get_report_id(report_date)
    eid = _get_entity_id(entity_name)
    row = _fetch_one(
        """
        SELECT amount_billion
        FROM commercial_paper
        WHERE report_id = ? AND entity_type_id = ?
        """,
        (rid, eid),
    )
    if row is None:
        raise ValueError(
            f"No commercial-paper data for entity '{entity_name}' on {report_date}."
        )
    return float(row[0])


def list_entities_with_commercial_paper(report_date: str, min_amount: float = 0.0) -> List[str]:
    """Return *all* entity names whose commercial-paper outstanding exceeds `min_amount`."""
    rid = _get_report_id(report_date)
    rows = _fetch_all(
        """
        SELECT et.name
        FROM commercial_paper cp
        JOIN entity_types et ON cp.entity_type_id = et.id
        WHERE cp.report_id = ? AND cp.amount_billion >= ?
        """,
        (rid, min_amount),
    )
    return [r[0] for r in rows]


def sum_commercial_paper(report_date: str, entity_names: List[str]) -> float:
    """Sum the outstanding commercial-paper for *multiple* entities."""
    total = 0.0
    for name in entity_names:
        total += get_commercial_paper_amount(report_date, name)
    return total


def calculate_percentage(part: float, whole: float, rounded: bool = True) -> Union[str, float]:
    """Utility to calculate `part / whole * 100`.  Mirrors the basic version."""
    if whole == 0:
        raise ValueError("'whole' cannot be zero when computing percentage.")
    pct = (part / whole) * 100
    return f"{round(pct)}%" if rounded else pct

###############################################################################
#                               Noise  tools                                 #
###############################################################################

def get_short_term_borrowing_amount(report_date: str, entity_name: str, borrowing_type: str) -> float:
    """Distractor: fetch short-term borrowing amount for an entity and type."""
    rid = _get_report_id(report_date)
    eid = _get_entity_id(entity_name)
    row = _fetch_one(
        """
        SELECT amount_billion
        FROM short_term_borrowings
        WHERE report_id = ? AND entity_type_id = ? AND borrowing_type = ?
        """,
        (rid, eid, borrowing_type),
    )
    if row is None:
        raise ValueError(
            f"No short-term borrowing of type '{borrowing_type}' for entity '{entity_name}' on {report_date}."
        )
    return float(row[0])


def list_fx_swap_notionals(report_date: str) -> List[float]:
    """Purely irrelevant: return the notionals of FX swaps for the given date."""
    rid = _get_report_id(report_date)
    rows = _fetch_all(
        "SELECT notional_usd_bn FROM fx_swaps WHERE report_id = ?", (rid,)
    )
    return [float(r[0]) for r in rows]
