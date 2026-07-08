"""tools_augmented.py
=================================================
High-level **tools** that an autonomous agent can invoke to explore the *augmented* synthetic
finance database (``synthetic_finance.db``).  The functions purposely hide the underlying SQL
schema so that an agent has to combine several abstractions – often in multiple hops – to
arrive at the final answer.

For the goodwill–percentage question the shortest *correct* path uses **three** conceptual
steps and therefore at least **three** tool calls:

1. `get_year_end_date(2014)` – discover that the fiscal-year-end ISO date is
   ``"2014-12-31"``.
2. `get_goodwill_entry("public", "2014-12-31")` and
   `get_goodwill_entry("consolidated", "2014-12-31")` – obtain amount & currency for the two
   relevant segments.
3. `convert_to_usd(amount, currency, date)` – (a no-op for USD, but mandatory if the agent
   wants to be robust to non-USD rows).  Once both amounts are in USD the agent can compute
   ``public / consolidated * 100`` on its own.

Several additional helper tools are provided.  They *can* be useful in other reasoning
trajectories but are **not** strictly necessary for this specific task and may mislead
simplistic agents.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional, Tuple, Dict

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper functions (NOT exposed as tools)                            
# ---------------------------------------------------------------------------

def _connect():
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: Tuple) -> Optional[sqlite3.Row]:
    con = _connect()
    try:
        con.row_factory = sqlite3.Row
        cur = con.execute(query, params)
        return cur.fetchone()
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Publicly exposed TOOLS                                                      
# ---------------------------------------------------------------------------

def get_year_end_date(fiscal_year: int) -> str:
    """Return the ISO-8601 calendar date that corresponds to *fiscal_year*-end.

    Example
    -------
    >>> get_year_end_date(2014)
    '2014-12-31'
    """
    row = _fetch_one(
        "SELECT iso_date FROM calendar_dates WHERE fiscal_year = ?", (fiscal_year,)
    )
    if row is None:
        raise ValueError(f"No year-end date found for fiscal year {fiscal_year}")
    return row["iso_date"]


def list_segments(date_iso: str) -> List[str]:
    """List all segment *names* that have a goodwill balance on *date_iso*.  The
    result is alphabetically sorted for deterministic output.
    """
    con = _connect()
    try:
        con.row_factory = lambda cursor, row: row[0]
        cur = con.execute(
            """
            SELECT s.name
            FROM goodwill_balances g
            JOIN segments s  ON s.segment_id = g.segment_id
            JOIN calendar_dates c ON c.date_id = g.date_id
            WHERE c.iso_date = ?
            ORDER BY s.name
            """,
            (date_iso,),
        )
        return cur.fetchall()
    finally:
        con.close()


def get_goodwill_entry(segment_name: str, date_iso: str) -> Dict[str, float | str]:
    """Retrieve the goodwill *amount* (in millions) and the *currency code* for a
    given *segment* on *date_iso*.

    Returns a dictionary ``{"amount_millions": <float>, "currency": <str>}``.
    Raises a ``ValueError`` if no row exists.
    """
    row = _fetch_one(
        """
        SELECT g.amount_millions AS amt, g.currency_code AS cur
        FROM goodwill_balances g
        JOIN segments s   ON s.segment_id = g.segment_id
        JOIN calendar_dates c ON c.date_id = g.date_id
        WHERE s.name = ? AND c.iso_date = ?
        """,
        (segment_name, date_iso),
    )
    if row is None:
        raise ValueError(
            f"No goodwill entry for segment '{segment_name}' on {date_iso}"
        )
    return {"amount_millions": row["amt"], "currency": row["cur"]}


def convert_to_usd(amount_millions: float, currency_code: str, date_iso: str) -> float:
    """Convert *amount_millions* from *currency_code* into **USD** using the FX rate
    stored for *date_iso*.

    The function always returns the value in millions of **USD**.  If the input
    *currency_code* is already "USD", the original amount is returned unchanged
    (with full float precision).
    """
    if currency_code.upper() == "USD":
        return amount_millions

    row = _fetch_one(
        """
        SELECT fx.usd_rate
        FROM fx_rates fx
        JOIN calendar_dates c ON c.date_id = fx.date_id
        WHERE fx.currency_code = ? AND c.iso_date = ?
        """,
        (currency_code.upper(), date_iso),
    )
    if row is None:
        raise ValueError(
            f"No FX rate available for {currency_code} on {date_iso}")
    usd_rate = row["usd_rate"]
    # If 1 unit of *currency_code* equals *usd_rate* USD, then the value in USD
    # is amount * usd_rate.
    return amount_millions * usd_rate


# ---------------------------------------------------------------------------
# Supplementary (potentially distracting) tools                               
# ---------------------------------------------------------------------------

def get_currency_description(currency_code: str) -> str:
    """Return the human-readable description (e.g. "United States Dollar") of a
    *currency_code* (ISO 4217).
    """
    row = _fetch_one(
        "SELECT description FROM currencies WHERE currency_code = ?", (currency_code.upper(),)
    )
    if row is None:
        raise ValueError(f"Currency code '{currency_code}' is not defined in the DB")
    return row["description"]


def get_category_segments(category: str) -> List[str]:
    """Return all segment names that are classified under *category* (e.g.
    "domestic", "international", "summary").  Results are alphabetically sorted.
    """
    con = _connect()
    try:
        con.row_factory = lambda cursor, row: row[0]
        cur = con.execute(
            "SELECT name FROM segments WHERE category = ? ORDER BY name", (category,)
        )
        return cur.fetchall()
    finally:
        con.close()


def average_goodwill_for_segment(segment_name: str, fiscal_year: int) -> float:
    """Compute the *average* goodwill balance (in USD millions) for the specified
    *segment* across all calendar dates that belong to *fiscal_year*.

    This function **converts all values to USD first**, so it is computationally
    more expensive than `get_goodwill_entry` and generally unnecessary for the
    simple December-31-only question – making it a nice red herring.
    """
    # Find all iso_dates that belong to the fiscal year
    con = _connect()
    try:
        con.row_factory = sqlite3.Row
        cur = con.execute(
            """
            SELECT c.iso_date, g.amount_millions, g.currency_code
            FROM goodwill_balances g
            JOIN segments s  ON s.segment_id = g.segment_id
            JOIN calendar_dates c ON c.date_id = g.date_id
            WHERE s.name = ? AND c.fiscal_year = ?
            """,
            (segment_name, fiscal_year),
        )
        rows = cur.fetchall()
    finally:
        con.close()

    if not rows:
        raise ValueError(
            f"Segment '{segment_name}' has no goodwill entries in fiscal year {fiscal_year}")

    total = 0.0
    for r in rows:
        total += convert_to_usd(r["amount_millions"], r["currency_code"], r["iso_date"])
    return total / len(rows)

