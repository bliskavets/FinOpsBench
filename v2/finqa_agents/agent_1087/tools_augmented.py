import os
import sqlite3
from datetime import datetime
from typing import List, Tuple, Optional

"""
Augmented toolset to be used by an LLM-style agent.
The tools are *thin abstractions* over the underlying SQLite database that is
created via `synthetic_db_generator_augmented.py`.

Each callable exposed here fulfils a *single* responsibility so that an agent
has to compose several of them (multi-hop reasoning) to ultimately derive the
answer – the market capitalisation of CMKTX common stock on 28-Mar-2005.

The path to the SQLite database can be overridden via the environment variable
`SYNTH_FIN_DB_PATH` (defaults to `synthetic_finance.db`).
"""

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as public tools)
# ---------------------------------------------------------------------------

def _db_path() -> str:
    return os.getenv("SYNTH_FIN_DB_PATH", "synthetic_finance.db")


def _scalar(sql: str, params: Tuple) -> Optional[any]:
    """Run SQL that returns a single value (or None if no row)."""
    con = sqlite3.connect(_db_path())
    try:
        cur = con.execute(sql, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        con.close()


def _rows(sql: str, params: Tuple = tuple()) -> List[tuple]:
    con = sqlite3.connect(_db_path())
    try:
        cur = con.execute(sql, params)
        return cur.fetchall()
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Public tool functions (exported via __all__)
# ---------------------------------------------------------------------------


def convert_readable_date_to_iso(date_text: str) -> str:
    """Convert a long-form date such as 'March 28, 2005' into ISO 'YYYY-MM-DD'."""
    return datetime.strptime(date_text, "%B %d, %Y").strftime("%Y-%m-%d")


def resolve_ticker_to_instrument_id(ticker: str) -> int:
    """Return the integer *instrument_id* for a given stock ticker.

    Example
    -------
    >>> resolve_ticker_to_instrument_id("CMKTX")  # → 1 (in our synthetic DB)
    """
    instrument_id = _scalar(
        "SELECT instrument_id FROM instruments WHERE ticker = ?;",
        (ticker.upper(),),
    )
    if instrument_id is None:
        raise ValueError(f"Unknown ticker '{ticker}'.")
    return int(instrument_id)


def get_calendar_date_id(iso_date: str) -> int:
    """Return the *date_id* for a given ISO date (YYYY-MM-DD)."""
    date_id = _scalar(
        "SELECT date_id FROM calendar_dates WHERE date_iso = ?;",
        (iso_date,),
    )
    if date_id is None:
        raise ValueError(f"Date '{iso_date}' not found in calendar.")
    return int(date_id)


def get_closing_price(instrument_id: int, date_id: int) -> float:
    """Fetch the *closing* price for an instrument on a calendar date."""
    price = _scalar(
        """
        SELECT price_value
        FROM   price_series
        WHERE  instrument_id = ?
          AND  date_id       = ?
          AND  price_type    = 'close';
        """,
        (instrument_id, date_id),
    )
    if price is None:
        raise ValueError("Closing price not available for supplied instrument/date combination.")
    return float(price)


def get_holders_of_record(instrument_id: int, date_id: int) -> int:
    """Return the *holders of record* count for an instrument on a particular day."""
    holders = _scalar(
        """
        SELECT holder_count
        FROM   holder_records
        WHERE  instrument_id = ?
          AND  date_id       = ?
          AND  holder_type   = 'holders_of_record';
        """,
        (instrument_id, date_id),
    )
    if holders is None:
        raise ValueError("Holder information missing for supplied instrument/date.")
    return int(holders)


def compute_market_cap(closing_price: float, holders_of_record: int) -> float:
    """Compute market cap using a simplified formula: price × holder_count."""
    return round(closing_price * holders_of_record, 2)

# ---- Distractor / supplementary tools (increase surface area) -------------


def get_dividend_amount(instrument_id: int, iso_date: str) -> float:
    """Return the cash dividend amount (per share) whose ex-date matches *iso_date*.
    Returns 0.0 if none found so that an agent can treat it like a regular value.
    """
    date_id = get_calendar_date_id(iso_date)
    amt = _scalar(
        "SELECT amount FROM dividends WHERE instrument_id = ? AND ex_date_id = ?;",
        (instrument_id, date_id),
    )
    return 0.0 if amt is None else float(amt)


def list_corporate_events(instrument_id: int, start_iso: str, end_iso: str) -> List[str]:
    """Return a list of corporate event types within a date window (noise helper)."""
    start_id = get_calendar_date_id(start_iso)
    end_id   = get_calendar_date_id(end_iso)
    rows = _rows(
        """
        SELECT event_type FROM corporate_events
        WHERE instrument_id = ? AND event_date_id BETWEEN ? AND ?;
        """,
        (instrument_id, start_id, end_id),
    )
    return [r[0] for r in rows]


__all__ = [
    # core tools that form the *correct* reasoning chain
    "convert_readable_date_to_iso",
    "resolve_ticker_to_instrument_id",
    "get_calendar_date_id",
    "get_closing_price",
    "get_holders_of_record",
    "compute_market_cap",
    # additional / distractor helpers
    "get_dividend_amount",
    "list_corporate_events",
]
