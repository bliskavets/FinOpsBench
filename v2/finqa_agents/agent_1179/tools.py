import sqlite3
from functools import lru_cache
from typing import Optional

DB_PATH = "synthetic_finance.db"  # The database is generated beforehand by synthetic_db_generator.py


@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Internal helper to open a read-only connection to the SQLite DB. We keep a
    cached connection so multiple tool calls are inexpensive. The connection
    is opened in read-only mode to prevent accidental modifications by an
    agent.
    """
    # URI with mode=ro opens the database read-only. The `check_same_thread=False`
    # allows reuse from different threads should the execution environment
    # decide to parallelise tool calls.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, check_same_thread=False)


# ---------------------------------------------------------------------------
# Helper mapping tools (make the agent do an extra hop before it can reach the
# price data).
# ---------------------------------------------------------------------------
SERIES_TO_SYMBOL = {
    "series a": "DISCA",
    "series b": "DISCB",
    "series c": "DISCK",
}

INDEX_TO_SYMBOL = {
    "s&p 500": "SP500",
}


def get_symbol_for_series(series_name: str) -> Optional[str]:
    """Translate a share class description such as "series c" into its quoting
    symbol (e.g. DISCK). Returns None if the series is unknown. Input is case
    insensitive and leading/trailing whitespace is ignored.
    """
    key = series_name.strip().lower()
    return SERIES_TO_SYMBOL.get(key)


def get_symbol_for_index(index_name: str) -> Optional[str]:
    """Translate a popular equity index name (e.g. "S&P 500") into the internal
    symbol we store in the database (e.g. SP500). Returns None if unknown.
    Input is case insensitive.
    """
    key = index_name.strip().lower()
    return INDEX_TO_SYMBOL.get(key)


# ---------------------------------------------------------------------------
# Core data retrieval tools
# ---------------------------------------------------------------------------

def get_price_on_date(symbol: str, trade_date: str) -> Optional[float]:
    """Return the closing price for a given symbol on a specific date
    (YYYY-MM-DD). Returns None if either the symbol/date combination does not
    exist in the database or the inputs are malformed.
    """
    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT close_price
        FROM daily_prices
        WHERE symbol = ? AND trade_date = ?
        """,
        (symbol.upper(), trade_date),
    )
    row = cur.fetchone()
    if row is None:
        return None
    return float(row[0])
