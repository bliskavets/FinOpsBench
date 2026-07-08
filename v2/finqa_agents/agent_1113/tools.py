import sqlite3
from pathlib import Path

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

############################
# Helper – internal use only
############################

def _get_conn():
    """Return a sqlite3 connection to the synthetic finance DB (read-only)."""
    return sqlite3.connect(_DB_PATH)

############################
# Domain specific tools
############################

def get_proved_properties_carrying_amount(year: int) -> float:
    """Return the carrying amount (before impairment) of proved oil & gas properties for the given year.

    The amount is returned in millions of USD (float).
    """
    query = (
        "SELECT carrying_amount_before_impairment_million "
        "FROM proved_properties_impairments WHERE year = ?"
    )
    with _get_conn() as conn:
        cur = conn.execute(query, (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No proved properties record for year {year}")
        return float(row[0])


def get_arobegin_amount_thousand(year: int) -> float:
    """Return the Asset Retirement Obligation carrying amount at the beginning of the period.

    The figure is stored in *thousands* of USD – the raw value from the table is
    therefore returned (float).
    """
    query = (
        "SELECT carrying_amount_begin_thousand "
        "FROM asset_retirement_obligation WHERE year = ?"
    )
    with _get_conn() as conn:
        cur = conn.execute(query, (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No ARO record for year {year}")
        return float(row[0])

############################
# Generic utility tools
############################

def convert_thousand_to_million(value_thousand: float) -> float:
    """Convert an amount expressed in thousands of USD to millions of USD."""
    return value_thousand / 1000.0


def calculate_percentage(part: float, whole: float, precision: int = 2) -> str:
    """Return a percentage string with the requested precision (e.g., '40.53%')."""
    if whole == 0:
        raise ZeroDivisionError("Whole cannot be zero when calculating percentage")
    pct = part / whole * 100.0
    return f"{pct:.{precision}f}%"