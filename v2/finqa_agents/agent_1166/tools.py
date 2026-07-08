import sqlite3
from pathlib import Path
from typing import Optional

# -----------------------------------------------------------------------------
# High-level finance helper tools
# -----------------------------------------------------------------------------
# These helper functions are the ONLY surface that an agent can use to retrieve
# structured information about the business case.  The underlying SQLite
# database is encapsulated here so the agent never interacts with SQL directly.
# -----------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection(db_path: Optional[Path] = None):
    """Return a *new* sqlite3 connection to the synthetic finance DB."""
    path = db_path or _DB_PATH
    return sqlite3.connect(path)


# ──────────────────────────────────────────────────────────────────────────────
# Primary data-access tools
# ──────────────────────────────────────────────────────────────────────────────

def get_operating_cash(year: int) -> float:
    """Return *net cash provided by operating activities* (in millions) for a given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2016, 2017).

    Returns
    -------
    float
        Dollar amount in millions.  Example: 1900.5
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT net_cash_operating FROM operating_cash_flows WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No operating cash-flow data for year {year}.")
        return float(row[0])


def get_working_capital_contribution(year: int) -> float:
    """Return the dollar amount (in millions) of operating-cash change that was driven by
    working-capital movements for a specified year.

    For example, for FY-2017 the cash contribution from working-capital changes
    was 111.6 (millions).
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT contribution FROM working_capital_changes WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No working-capital contribution data is stored for fiscal year {year}."
            )
        return float(row[0])


# ──────────────────────────────────────────────────────────────────────────────
# Derived-metric helper tool (makes the path multi-hop)
# ──────────────────────────────────────────────────────────────────────────────

def get_operating_cash_increase(start_year: int, end_year: int) -> float:
    """Compute the increase (positive or negative) in net cash provided by
    operating activities between two fiscal years.

    This helper *derives* a value rather than simply exposing raw data.  An
    agent could call `get_operating_cash` twice and do the math internally, but
    calling this tool adds an additional, optional hop in the reasoning chain.
    """
    start_val = get_operating_cash(start_year)
    end_val = get_operating_cash(end_year)
    return end_val - start_val
