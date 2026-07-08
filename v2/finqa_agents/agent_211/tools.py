import sqlite3
from datetime import date
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # default location used by synthetic_db_generator.py


def _get_connection(db_path: Optional[str] = None):
    """Internal helper to obtain a read-only SQLite connection."""
    path = db_path or _DB_PATH
    # uri mode with immutable=1 opens DB read-only which is safer when many tools may run in parallel
    if not path.startswith("file:"):
        # Convert to URI so we can add immutable flag.
        path = f"file:{path}?immutable=1"
    return sqlite3.connect(path, uri=True)


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def fetch_quarter_high_price(year: int, quarter_label: str, db_path: Optional[str] = None) -> float:
    """Return the highest share price recorded for the given calendar *year* and *quarter_label* (e.g., 'Q4').
    The information is looked up in the quarter_prices table inside the finance database.
    """
    query = (
        "SELECT high_price FROM quarter_prices "
        "WHERE year = ? AND quarter_label = ? LIMIT 1;"
    )
    with _get_connection(db_path) as conn:
        cur = conn.execute(query, (year, quarter_label))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No high-price record found for year={year}, quarter_label='{quarter_label}'."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def fetch_daily_closing_price(as_of: str, db_path: Optional[str] = None) -> float:
    """Return the closing share price for the trading *as_of* date (ISO format YYYY-MM-DD).
    Example: fetch_daily_closing_price('2007-02-22') -> 40.38
    """
    # Accept either date string or datetime.date instance
    if isinstance(as_of, date):
        as_of_str = as_of.isoformat()
    else:
        as_of_str = str(as_of)

    query = "SELECT close FROM daily_closing_prices WHERE as_of = ? LIMIT 1;"
    with _get_connection(db_path) as conn:
        cur = conn.execute(query, (as_of_str,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No closing price found for date {as_of_str}.")
        return float(row[0])


# ---------------------------------------------------------------------------
# Tool 3
# ---------------------------------------------------------------------------

def calculate_percentage_growth(initial_price: float, final_price: float, precision: int = 1) -> float:
    """Calculate percentage growth from *initial_price* to *final_price*.
    Returned value is rounded to *precision* decimal places.
    Example: calculate_percentage_growth(38.74, 40.38) -> 4.2
    """
    if initial_price == 0:
        raise ValueError("Initial price cannot be zero when computing growth rate.")
    growth = (final_price - initial_price) / initial_price * 100
    return round(growth, precision)
