"""tools.py

A collection of domain-specific helper functions ("tools") that an agent can
call to retrieve curated pieces of information from the synthetic_finance.db
SQLite database.  Direct, ad-hoc SQL access is **not** exposed; each tool
encapsulates one well-defined query that is relevant to the mortgage‐loan
repurchase-liability roll-forward.

Every function returns an **integer** amount expressed in millions of USD and
raises a RuntimeError if the requested data is unavailable.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _query_amount(year: int, line_item: str, db_path: Optional[Path] = None) -> int:
    """Fetch the unique amount for the given year & line item.

    Parameters
    ----------
    year : int
        Fiscal year being requested (e.g. 2013).
    line_item : str
        Exact descriptive label used in the database
        (e.g. "repurchase liability at end of period").
    db_path : pathlib.Path, optional
        Location of the SQLite file; defaults to *synthetic_finance.db* in the
        working directory.
    """
    db_path = db_path or _DB_PATH

    if not db_path.exists():
        raise RuntimeError(
            f"Expected database not found at {db_path}. Did you run the "
            "synthetic_db_generator.py script?"
        )

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_mm
              FROM repurchase_liability_rollforward
             WHERE year = ? AND line_item = ?
            """,
            (year, line_item),
        )
        row = cur.fetchone()

    if row is None:
        raise RuntimeError(f"No entry found for year={year}, line_item='{line_item}'.")

    return int(row[0])


# ---------------------------------------------------------------------------
# Public tools – these are what the agent will interact with
# ---------------------------------------------------------------------------

def get_repurchase_liability_end(year: int) -> int:
    """Return the *reported* ending balance of the mortgage repurchase liability
    roll-forward for the specified fiscal year (in millions)."""
    return _query_amount(year, "repurchase liability at end of period")


def get_reclassification_to_litigation_reserve(year: int) -> int:
    """Return the amount (in millions, signed) that was reclassified to the
    litigation reserve for the given year.  If the firm recorded no such
    reclassification the function still returns *0* (zero)."""
    return _query_amount(year, "reclassification to litigation reserve")
