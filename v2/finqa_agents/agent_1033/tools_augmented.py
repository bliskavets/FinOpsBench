"""Extended set of tools that operate on the *augmented* synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.

The tools intentionally expose only high-level, business-centric operations –
the agent is **not** allowed to run arbitrary SQL.  Some tools are genuinely
useful for the ROI computation task, while others are present only to add
realistic noise / decoys so that the agent needs to reason about which ones
matter.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Dict, List, Tuple, Optional

_DB_PATH = "synthetic_finance.db"  # default relative path (overridden in tests)

# =============================================================================
# Internal helpers – NOT exposed as public tools
# =============================================================================

def _connect(path: str | None = None) -> sqlite3.Connection:  # pragma: no cover
    """Return a *readonly* connection to the SQLite database."""
    return sqlite3.connect(path or _DB_PATH)


def _normalise_index_name(name: str) -> str:
    return name.strip().lower()


def _parse_date(date_str: str) -> str:
    """Convert a variety of user-provided date strings into canonical ISO YYYY-MM-DD."""
    ds = date_str.strip()

    # 1️⃣  Already ISO?
    try:
        dt = datetime.strptime(ds, "%Y-%m-%d")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        pass

    # 2️⃣  U.S. M/D/YYYY format (scenario style)
    for fmt in ("%m/%d/%Y", "%m/%d/%y"):
        try:
            dt = datetime.strptime(ds, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue

    raise ValueError(f"Unrecognised date format: {date_str}")


# =============================================================================
# Public TOOLS – These are the functions the agent can call
# =============================================================================

def list_all_benchmarks() -> List[str]:
    """Return the names of *all* indices / benchmarks present in the DB."""
    with _connect() as conn:
        cur = conn.execute("SELECT name FROM indices ORDER BY name")
        return [r[0] for r in cur.fetchall()]


def get_index_metadata(index_name: str) -> Dict[str, Optional[str]]:
    """Return a dict with meta-data for *index_name* (category, region …)."""
    idx = _normalise_index_name(index_name)
    with _connect() as conn:
        cur = conn.execute("SELECT id, category, region FROM indices WHERE name = ?", (idx,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Index '{index_name}' not found in database")
    _id, category, region = row
    return {"category": category, "region": region}


def list_available_dates(index_name: str) -> List[str]:
    """Return all observation dates stored for *index_name* (ISO strings)."""
    idx = _normalise_index_name(index_name)
    query = (
        "SELECT d.iso_date "
        "  FROM index_cumulative_values v "
        "  JOIN indices i ON i.id = v.index_id "
        "  JOIN date_dim d ON d.id = v.date_id "
        " WHERE i.name = ? "
        " ORDER BY d.iso_date"
    )
    with _connect() as conn:
        cur = conn.execute(query, (idx,))
        return [r[0] for r in cur.fetchall()]


def get_index_value_on_date(index_name: str, date: str) -> float:
    """Return the cumulative *$100-basis* value for *index_name* at *date*."""
    idx = _normalise_index_name(index_name)
    iso_date = _parse_date(date)
    query = (
        "SELECT v.investment_val "
        "  FROM index_cumulative_values v "
        "  JOIN indices i  ON i.id  = v.index_id "
        "  JOIN date_dim d ON d.id  = v.date_id "
        " WHERE i.name = ? AND d.iso_date = ?"
    )
    with _connect() as conn:
        cur = conn.execute(query, (idx, iso_date))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No cumulative value recorded for index '{index_name}' on {iso_date}"
        )
    return float(row[0])


def get_first_and_last_values_between(
    index_name: str, start_date: str, end_date: str
) -> Tuple[float, float]:
    """Return a tuple ``(first_value, last_value)`` of the *earliest* value on
    or after *start_date* and the *latest* value on or before *end_date*.

    This helper can be useful when the desired dates are not guaranteed to be
    present exactly in the DB – though in our scenario they are.  We still
    expose this tool to encourage multi-step reasoning.
    """
    idx = _normalise_index_name(index_name)
    start_iso, end_iso = map(_parse_date, (start_date, end_date))

    with _connect() as conn:
        # Earliest ≥ start_date
        cur = conn.execute(
            """
            SELECT v.investment_val
              FROM index_cumulative_values v
              JOIN indices  i ON i.id = v.index_id
              JOIN date_dim d ON d.id = v.date_id
             WHERE i.name = ? AND d.iso_date >= ?
             ORDER BY d.iso_date ASC
             LIMIT 1
            """,
            (idx, start_iso),
        )
        first_row = cur.fetchone()

        # Latest ≤ end_date
        cur = conn.execute(
            """
            SELECT v.investment_val
              FROM index_cumulative_values v
              JOIN indices  i ON i.id = v.index_id
              JOIN date_dim d ON d.id = v.date_id
             WHERE i.name = ? AND d.iso_date <= ?
             ORDER BY d.iso_date DESC
             LIMIT 1
            """,
            (idx, end_iso),
        )
        last_row = cur.fetchone()

    if not first_row or not last_row:
        raise ValueError("Could not find values within the specified range")

    return float(first_row[0]), float(last_row[0])


def calculate_percentage_change(initial_value: float, final_value: float) -> float:
    """Return ``(final − initial) / initial × 100`` as a float."""
    if initial_value == 0:
        raise ValueError("Initial value cannot be zero when computing percentage change")
    return (final_value - initial_value) / initial_value * 100.0

# -----------------------------------------------------------------------------
#  DECOY / LESS-USEFUL TOOLS (to increase search space)
# -----------------------------------------------------------------------------

def get_daily_closing_price(ticker: str, date: str) -> float:
    """Return the *decoy* daily close price for a random equity ticker.

    These numbers are unrelated to the ROI task but are present to distract
    naive agents that indiscriminately explore all tools.
    """
    iso_date = _parse_date(date)
    with _connect() as conn:
        cur = conn.execute(
            "SELECT close_px FROM daily_prices WHERE ticker = ? AND trade_date = ?",
            (ticker.upper(), iso_date),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError("Price not found for the given ticker/date – maybe try another")
    return float(row[0])


def list_tickers_with_price_data() -> List[str]:
    """Return a list of equity tickers for which *decoy* daily price data exists."""
    with _connect() as conn:
        cur = conn.execute("SELECT DISTINCT ticker FROM daily_prices ORDER BY ticker")
        return [r[0] for r in cur.fetchall()]