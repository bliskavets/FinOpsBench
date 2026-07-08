import sqlite3
from typing import Tuple, Optional

DB_PATH = "synthetic_finance.db"  # default path for the augmented database

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Optional[tuple]:
    """Run a SELECT statement that is expected to return a single row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---------------------------------------------------------------------------
# Public tools – these are the ONLY interfaces the agent will get access to.
# ---------------------------------------------------------------------------

def get_fiscal_year_id(year: int) -> int:
    """
   Return the internal identifier (primary-key) for the supplied fiscal year.
   Example – input: 2006  →  output: 17  (value depends on synthetic DB)
   This ID is required by other tools that query facts for that year.
    """
    row = _fetch_one("SELECT id FROM fiscal_years WHERE year = ?", (year,))
    if row is None:
        raise ValueError(f"Fiscal year {year} not found in database.")
    return int(row[0])


def get_segment_id(segment_name: str) -> int:
    """
   Return the internal identifier for a reporting segment given its name (case-insensitive).
   Example – input: "food and ingredients"  →  output: 4 (depends on DB).
   Many other tools expect this numeric identifier instead of the human name.
    """
    row = _fetch_one(
        "SELECT id FROM segments WHERE LOWER(name) = LOWER(?)", (segment_name,)
    )
    if row is None:
        raise ValueError(f"Segment '{segment_name}' not found in database.")
    return int(row[0])


def get_sales_millions(fiscal_year_id: int, segment_id: int) -> Tuple[float, str]:
    """
   Return the net sales figure (in millions, *as stored*) for a (year, segment) pair
    together with the currency code used for that record.

    The synthetic DB stores figures in a variety of currencies to add noise; this
    tool does *not* perform any currency conversion – it merely exposes the raw
    facts. Use `convert_to_usd` if you need dollar amounts.

    Output example: (3189, 'USD')
    """
    row = _fetch_one(
        """
        SELECT sf.net_sales_millions, c.code
        FROM sales_figures sf
        JOIN currencies c         ON c.id  = sf.currency_id
        WHERE sf.fiscal_year_id = ? AND sf.segment_id = ?
        """,
        (fiscal_year_id, segment_id),
    )
    if row is None:
        raise ValueError("No sales figure found for supplied (year_id, segment_id).")
    return float(row[0]), str(row[1])


def get_usd_rate(currency_code: str) -> float:
    """
   Return the exchange-rate stored in the database that converts *from* the
    supplied currency *to* USD.
   Example – input: 'EUR'  →  output: 1.12  (meaning 1 EUR * 1.12 = USD value)
    """
    row = _fetch_one(
        "SELECT usd_rate FROM currencies WHERE code = ?", (currency_code.upper(),)
    )
    if row is None:
        raise ValueError(f"Currency '{currency_code}' not found.")
    return float(row[0])


def convert_to_usd(amount_millions: float, currency_code: str) -> float:
    """
   Convert the supplied *amount* (in millions) from a given currency into USD-millions
    using the database exchange-rate table.
   If `currency_code` is already 'USD', the value is returned unchanged.
    """
    if currency_code.upper() == "USD":
        return amount_millions
    rate = get_usd_rate(currency_code)
    return amount_millions * rate


def calculate_percentage(part: float, whole: float) -> str:
    """
   Compute what percentage `part` represents of `whole`, rounded to the nearest
    whole number, and return a string with a trailing '%'.
   Example – 3189 & 11482  →  '28%'
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when calculating percentage.")
    pct = round((part / whole) * 100)
    return f"{pct}%"