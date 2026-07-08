"""tools.py – High-level helper functions for querying the synthetic finance
SQLite database and performing basic calculations.

Each function is meant to work as a standalone *tool* that an LLM agent can
invoke.  Direct SQL access is intentionally hidden – the agent must rely on
these abstractions.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")


def _open_db(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Open the SQLite database in *read-only* mode.

    Parameters
    ----------
    db_path : Path | str | None, optional
        Custom path to the DB file.  If *None*, the default synthetic DB path
        in the current working directory is used.
    """
    target = Path(db_path) if db_path else _DB_PATH
    # URI syntax is the easiest way to enforce read-only mode.
    uri = f"file:{target}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tools – these will be visible to the agent.
# ---------------------------------------------------------------------------

def get_allowance_amount(year: int, allowance_type: str) -> float:
    """Return the dollar amount (in millions) for a specific **allowance type**
    and **year**.

    Parameters
    ----------
    year : int
        Calendar year of interest (e.g. 2018).
    allowance_type : str
        Either "other" or "borrowed" (case-insensitive; extra words such as
        "funds used during construction" are ignored).

    Returns
    -------
    float
        Dollar amount recorded for the requested allowance.
    """
    # normalise the text so that fancy descriptions such as
    # "allowance for borrowed funds used during construction" still match.
    norm_type = "borrowed" if "borrowed" in allowance_type.lower() else "other"

    with _open_db() as conn:
        cur = conn.execute(
            """
            SELECT amount
            FROM   afudc_allowances
            WHERE  year = ? AND allowance_type = ?
            """,
            (year, norm_type),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No data for year {year!r} and type {norm_type!r}.")

    return float(row[0])


def list_available_years() -> List[int]:
    """Return a sorted list of calendar years present in the database."""
    with _open_db() as conn:
        cur = conn.execute("SELECT DISTINCT year FROM afudc_allowances;")
        years = [int(r[0]) for r in cur.fetchall()]
    return sorted(years)


def list_allowance_types() -> List[str]:
    """Return the different allowance types tracked in the database.

    The strings are the canonical identifiers used internally ("other",
    "borrowed")."""
    with _open_db() as conn:
        cur = conn.execute("SELECT DISTINCT allowance_type FROM afudc_allowances;")
        types = [str(r[0]) for r in cur.fetchall()]
    return sorted(types)


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return *numerator* as a percentage of *denominator*.

    The result is rounded to the requested number of *decimals* and formatted
    with a trailing percent sign.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage.")

    pct = numerator / denominator * 100
    format_spec = f".{decimals}f"  # e.g. ".1f"
    return format(pct, format_spec) + "%"