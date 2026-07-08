"""tools_augmented.py
-----------------------------------------------------------------------
High-level, **task-oriented** helpers that wrap the augmented SQLite
finance database produced by `synthetic_db_generator_augmented.py`.
All helpers are intentionally *granular* so that a correct reasoning
trajectory requires two or more distinct calls in order to arrive at the
final percentage requested by the scenario.

The relevant logical hops are expected to be:

1. Identify the quarter of interest ("Q4 2007").  The agent can call
   `get_quarter_date_range()` to transform that symbolic quarter name
   into an explicit date window.
2. Use that date window with `get_total_shares_repurchased()` to obtain
   the **denominator** – the aggregate number of shares bought in that
   quarter.
3. Retrieve the detailed attested-share events via
   `list_employee_attested_events()` and run them through
   `sum_attested_shares()` to calculate the **numerator**.
4. Compute the percentage.

Several supplementary (distractor) tools are provided; they emulate a
richer real-world finance data corpus and are *not* required for the
optimal path but might tempt a less disciplined agent.
-----------------------------------------------------------------------"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple, Any

###############################################################################
# Shared constant – single source of truth for DB location
###############################################################################
DEFAULT_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Utility – internal context-manager for DB connections (tiny helper)
###############################################################################

def _get_connection(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:  # noqa: D401
    """Return a *new* SQLite connection to the augmented synthetic DB."""
    return sqlite3.connect(db_path)

###############################################################################
# Core TOOLS required to reach the correct answer
###############################################################################

def list_quarters_for_year(year: int) -> List[str]:  # noqa: D401
    """Return the list of quarter labels (e.g. "Q4 2007") that belong to *year*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT label FROM quarters
            WHERE year = ?
            ORDER BY quarter_number;
            """,
            (year,),
        )
        return [r[0] for r in cur.fetchall()]


def get_quarter_date_range(quarter_label: str) -> Tuple[str, str]:  # noqa: D401
    """Return the *(start_date, end_date)* ISO strings for *quarter_label*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT start_date, end_date
            FROM quarters
            WHERE label = ?;
            """,
            (quarter_label,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown quarter label: {quarter_label}")
        return str(row[0]), str(row[1])


def get_total_shares_repurchased(start_date: str, end_date: str) -> int:  # noqa: D401
    """Sum `shares_purchased` for repurchases whose *repurchase_date* falls
    between *start_date* and *end_date* (inclusive)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(shares_purchased)
            FROM share_repurchases
            WHERE repurchase_date BETWEEN ? AND ?;
            """,
            (start_date, end_date),
        )
        result = cur.fetchone()[0]
        if result is None:
            raise ValueError("No repurchase activity in the given date range")
        return int(result)


def list_employee_attested_events(quarter_label: str) -> List[Dict[str, Any]]:  # noqa: D401
    """Return a list with detailed attested-share events for *quarter_label*.

    Each list item is a dict:
        {"employee_name": str, "shares_attested": int, "reason": str}
    """
    query = (
        """
        SELECT e.name, ev.shares_attested, ev.reason
        FROM employee_attested_events AS ev
        JOIN quarters  AS q  ON q.id  = ev.quarter_id
        JOIN employees AS e  ON e.id  = ev.employee_id
        WHERE q.label = ?;
        """
    )

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (quarter_label,))
        rows = cur.fetchall()
        # Convert to list[dict]
        return [
            {"employee_name": name, "shares_attested": int(shares), "reason": reason}
            for name, shares, reason in rows
        ]


def sum_attested_shares(events: List[Dict[str, Any]]) -> int:  # noqa: D401
    """Given the list of *events* yielded by `list_employee_attested_events`,
    compute the total shares attested by all employees."""
    return sum(ev["shares_attested"] for ev in events)

###############################################################################
# Supplementary / Distractor tools – *not* required for optimal trajectory
###############################################################################

def get_employee_names() -> List[str]:  # noqa: D401
    """Return the names of all employees known to the system (noise helper)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM employees ORDER BY name;")
        return [r[0] for r in cur.fetchall()]


def get_average_price_by_month(year: int, month: int) -> float:  # noqa: D401
    """Return the average *avg_price_paid* for share repurchases carried out in
    the specified *month* of *year* (noise helper)."""
    # Construct YYYY-MM pattern (e.g. "2007-10%")
    if not 1 <= month <= 12:
        raise ValueError("month must be in 1‥12")
    month_pattern = f"{year:04d}-{month:02d}%"

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(avg_price_paid) FROM share_repurchases
            WHERE repurchase_date LIKE ?;
            """,
            (month_pattern,),
        )
        value = cur.fetchone()[0]
        if value is None:
            raise ValueError("No repurchase records for the given month")
        return float(value)

###############################################################################
# END OF FILE
###############################################################################