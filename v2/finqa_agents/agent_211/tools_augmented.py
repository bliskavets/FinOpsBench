import sqlite3
from datetime import date
from typing import Optional, Dict, Any

"""
Tools for Augmented Synthetic Finance DB
----------------------------------------
These functions are the ONLY interface an autonomous agent will have to the
underlying database created by ``synthetic_db_generator_augmented.py``.
They purposefully expose *just enough* granularity so that an agent must chain
multiple calls (multi-hop reasoning) in order to arrive at the correct answer.

Schema recap (see generator for full details):
  share_classes(symbol  UNIQUE)                  e.g. 'A', 'B'
  quarters(year, quarter_label, start_date, end_date)
  quarter_price_stats(quarter_id, share_class_id, high_price, low_price)
  daily_prices(trade_date, share_class_id, close, volume)

Only share-class *A* information for Q4-2006 (high=38.74) and trade date
2007-02-22 (close=40.38) are relevant for the final answer, but a variety of
"decoy" records exist to increase difficulty.
"""

_DB_PATH = "synthetic_finance.db"  # default path used by the DB generators


# ---------------------------------------------------------------------------
# Internal helpers (NOT intended to be called by the agent directly)
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a read-only SQLite connection (immutable flag)."""
    path = db_path or _DB_PATH
    if not path.startswith("file:"):
        path = f"file:{path}?immutable=1"
    return sqlite3.connect(path, uri=True)


def _lookup_id(conn: sqlite3.Connection, table: str, col: str, value) -> int:
    cur = conn.execute(f"SELECT id FROM {table} WHERE {col} = ? LIMIT 1;", (value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No matching row in {table}.{col} for value '{value}'.")
    return row[0]


# ---------------------------------------------------------------------------
# TOOL 1 — Quarter Metadata Lookup
# ---------------------------------------------------------------------------

def lookup_quarter(year: int, quarter_label: str, *, db_path: Optional[str] = None) -> Dict[str, Any]:
    """Return metadata for a calendar quarter.

    Parameters
    ----------
    year : int
        Four-digit calendar year (e.g., 2006)
    quarter_label : str
        One of 'Q1', 'Q2', 'Q3', 'Q4'.  Case-insensitive.

    Returns
    -------
    dict with keys: id (int), year (int), quarter_label (str), start_date (str), end_date (str)
    """
    qlabel_norm = quarter_label.upper()
    with _get_connection(db_path) as conn:
        cur = conn.execute(
            "SELECT id, year, quarter_label, start_date, end_date "
            "FROM quarters WHERE year = ? AND quarter_label = ? LIMIT 1;",
            (year, qlabel_norm),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Quarter {qlabel_norm} {year} not found.")
        return {
            "id": row[0],
            "year": row[1],
            "quarter_label": row[2],
            "start_date": row[3],
            "end_date": row[4],
        }


# ---------------------------------------------------------------------------
# TOOL 2 — High-/Low-Price Retrieval for a Quarter
# ---------------------------------------------------------------------------

def fetch_price_for_quarter(quarter_id: int, share_class_symbol: str, *, stat: str = "high", db_path: Optional[str] = None) -> float:
    """Return the *high* or *low* price recorded for ``share_class_symbol`` during the specified quarter.

    The caller must first obtain a valid ``quarter_id`` via ``lookup_quarter``.

    Parameters
    ----------
    quarter_id : int
        Primary-key value from the ``quarters`` table.
    share_class_symbol : str
        'A', 'B', etc.
    stat : str, optional
        Either 'high' or 'low'.  Defaults to 'high'.

    Returns
    -------
    float : the requested price value.
    """
    if stat.lower() not in {"high", "low"}:
        raise ValueError("stat must be 'high' or 'low'")
    col = "high_price" if stat.lower() == "high" else "low_price"

    with _get_connection(db_path) as conn:
        sc_id = _lookup_id(conn, "share_classes", "symbol", share_class_symbol.upper())
        cur = conn.execute(
            f"SELECT {col} FROM quarter_price_stats WHERE quarter_id = ? AND share_class_id = ? LIMIT 1;",
            (quarter_id, sc_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Price stat not found for quarter_id={quarter_id}, share_class='{share_class_symbol}'."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 3 — Daily Closing Price
# ---------------------------------------------------------------------------

def fetch_daily_closing_price(trade_date: str | date, share_class_symbol: str, *, db_path: Optional[str] = None) -> float:
    """Return the closing share price for ``share_class_symbol`` on the given ``trade_date``.

    Parameters
    ----------
    trade_date : str or datetime.date
        ISO date string (YYYY-MM-DD) or ``date`` instance.
    share_class_symbol : str
        Stock class symbol.

    Returns
    -------
    float : closing price.
    """
    date_str = trade_date.isoformat() if isinstance(trade_date, date) else str(trade_date)
    with _get_connection(db_path) as conn:
        sc_id = _lookup_id(conn, "share_classes", "symbol", share_class_symbol.upper())
        cur = conn.execute(
            "SELECT close FROM daily_prices WHERE trade_date = ? AND share_class_id = ? LIMIT 1;",
            (date_str, sc_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No closing price for {share_class_symbol} on {date_str}.")
        return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 4 — Percentage-Growth Calculator (utility, DB-agnostic)
# ---------------------------------------------------------------------------

def calculate_percentage_growth(initial_price: float, final_price: float, *, precision: int = 1) -> float:
    """Compute percentage growth from ``initial_price`` to ``final_price``.

    The result is rounded to ``precision`` decimal places (default = 1).
    """
    if initial_price == 0:
        raise ValueError("Initial price cannot be zero when computing growth rate.")
    pct = (final_price - initial_price) / initial_price * 100.0
    return round(pct, precision)


# ---------------------------------------------------------------------------
# TOOL 5 — Decoy Helper (not required to answer, potential distractor)
# ---------------------------------------------------------------------------

def calculate_absolute_change(initial_price: float, final_price: float) -> float:
    """Return the absolute (non-percentage) price change.

    This function is *not* needed for the final answer but may appear tempting
    to an inexperienced agent.
    """
    return round(final_price - initial_price, 2)
