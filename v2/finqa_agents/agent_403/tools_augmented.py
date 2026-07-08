import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a SQLite connection to the augmented finance DB."""
    return sqlite3.connect(DB_PATH)


def _fetch_single_value(query: str, params: tuple):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for query: " + query % params)
        return row[0]


def _fetch_benchmark_id(benchmark_name: str) -> int:
    return _fetch_single_value(
        "SELECT id FROM benchmarks WHERE LOWER(name)=LOWER(?)",
        (benchmark_name,),
    )


def _fetch_currency_id(currency_code: str) -> int:
    return _fetch_single_value(
        "SELECT id FROM currencies WHERE UPPER(code)=UPPER(?)",
        (currency_code,),
    )

# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------


def list_available_benchmarks() -> List[str]:
    """Return all benchmark names stored in the augmented database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM benchmarks ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def list_available_currencies() -> List[str]:
    """Return all currency ISO codes that exist in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT code FROM currencies ORDER BY code")
        return [row[0] for row in cur.fetchall()]


def list_benchmark_currencies(benchmark_name: str) -> List[str]:
    """Return currency codes in which a benchmark is recorded (useful discovery step)."""
    bid = _fetch_benchmark_id(benchmark_name)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT c.code
            FROM benchmark_prices bp
            JOIN currencies c ON c.id = bp.currency_id
            WHERE bp.benchmark_id=?
            ORDER BY c.code
            """,
            (bid,),
        )
        return [row[0] for row in cur.fetchall()]


def get_price_in_currency(benchmark_name: str, year: int, currency_code: str) -> float:
    """
    Retrieve a benchmark price expressed in the desired currency for a given year.
    The function does **not** perform FX conversion; it only returns the stored value.
    """
    bid = _fetch_benchmark_id(benchmark_name)
    cid = _fetch_currency_id(currency_code)
    return float(
        _fetch_single_value(
            "SELECT price FROM benchmark_prices WHERE benchmark_id=? AND year=? AND currency_id=?",
            (bid, year, cid),
        )
    )


def get_fx_rate_usd(currency_code: str) -> float:
    """
    Return the numeric rate (1 unit of given currency = ? USD). For USD, returns 1.0.
    """
    return float(
        _fetch_single_value(
            "SELECT usd_rate FROM currencies WHERE UPPER(code)=UPPER(?)",
            (currency_code,),
        )
    )


def convert_currency(amount: float, from_currency: str, to_currency: str) -> float:
    """
    Convert an amount between two currencies using the stored FX spot rates.
    Example: convert_currency(100, "EUR", "USD") -> 112.0 if 1 EUR = 1.12 USD.
    Rounding is deferred to the caller.
    """
    usd_per_from = get_fx_rate_usd(from_currency)
    usd_per_to = get_fx_rate_usd(to_currency)
    if usd_per_to == 0:
        raise ZeroDivisionError("Invalid USD rate for currency: " + to_currency)
    usd_amount = amount * usd_per_from
    return usd_amount / usd_per_to


def compute_percentage_change(old_price: float, new_price: float, decimals: int = 1) -> float:
    """
    Compute percent change between two numeric prices.
    Positive indicates an increase; negative indicates a decrease.
    """
    if old_price == 0:
        raise ZeroDivisionError("old_price cannot be zero for percentage computation")
    pct = (new_price - old_price) / old_price * 100.0
    return round(pct, decimals)

# ---------------------------------------------------------------------------
# Convenience / decoy tools (they are safe but not strictly required)
# ---------------------------------------------------------------------------


def get_latest_price(benchmark_name: str, currency_code: str = "USD") -> float:
    """Return the most recent year available for a benchmark (decoy helper)."""
    bid = _fetch_benchmark_id(benchmark_name)
    cid = _fetch_currency_id(currency_code)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT price FROM benchmark_prices
            WHERE benchmark_id=? AND currency_id=?
            ORDER BY year DESC LIMIT 1
            """,
            (bid, cid),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No price for benchmark/currency pair")
        return float(row[0])

__all__ = [
    "list_available_benchmarks",
    "list_available_currencies",
    "list_benchmark_currencies",
    "get_price_in_currency",
    "convert_currency",
    "compute_percentage_change",
    "get_latest_price",
]