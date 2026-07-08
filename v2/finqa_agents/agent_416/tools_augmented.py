"""tools_augmented.py
---------------------------------
Augmented tool-set that accesses the richer synthetic_finance.db created by
`synthetic_db_generator_augmented.py`.

Only **some** of the functions are actually required to reach the correct
answer – the rest serve as realistic distractions so that an agent must pick
an appropriate reasoning path rather than brute-forcing the DB.
"""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional

DB_PATH = "synthetic_finance.db"  # single source of truth for the DB file

###############################################################################
# Low-level helpers (NOT exposed as tools)                                    #
###############################################################################

def _fetch_all(query: str, params: tuple | list | None = None) -> List[tuple]:
    """Utility wrapper that returns all rows for the given SELECT statement."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params or [])
        return cur.fetchall()
    finally:
        conn.close()


def _fetch_one(query: str, params: tuple | list | None = None) -> Optional[Any]:
    """Fetch the first column of the first row returned (or None if no rows)."""
    rows = _fetch_all(query, params)
    return None if len(rows) == 0 else rows[0][0]

###############################################################################
# Public tools that will be wired into the agent                              #
###############################################################################

# --- Core tools – actually useful for the task -----------------------------

def list_maturity_categories() -> List[str]:
    """
    Return the textual names of all maturity schedule categories available in
    the database (e.g. "scheduled", "aggregate").
    """
    rows = _fetch_all("SELECT category_name FROM maturity_categories ORDER BY category_name;")
    return [r[0] for r in rows]


def list_year_labels_in_category(category_name: str) -> List[str]:
    """
    For a given category name (e.g. "scheduled") return **all** associated
    year labels ordered by their chronological index stored in the `calendars`
    helper table.  Example return value: ["2008", "2009", "2010", ...]
    """
    rows = _fetch_all(
        """
        SELECT dm.year_label
        FROM debt_maturities AS dm
        JOIN maturity_categories AS mc  ON dm.category_id = mc.category_id
        JOIN calendars          AS cal ON dm.year_label = cal.year_label
        WHERE mc.category_name = ?
        ORDER BY cal.seq_index ASC
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def get_year_sequence_index(year_label: str) -> int:
    """
    Return the chronological sequence index (1, 2, 3, …) that corresponds to a
    particular year label within the `calendars` dimension table.
    """
    idx = _fetch_one("SELECT seq_index FROM calendars WHERE year_label = ?;", (year_label,))
    if idx is None:
        raise ValueError(f"Unknown year label '{year_label}'.")
    return int(idx)


def get_debt_maturity_amount(year_label: str) -> int:
    """
    Retrieve the cash amount (in thousands) that the company expects to pay in
    the specified calendar year **regardless of category**.  Raises an error
    if the label is not present.
    """
    amt = _fetch_one(
        "SELECT amount_thousands FROM debt_maturities WHERE year_label = ? LIMIT 1;",
        (year_label,),
    )
    if amt is None:
        raise ValueError(f"No maturity information found for '{year_label}'.")
    return int(amt)

# --- Noise / distraction tools ---------------------------------------------

def list_all_instruments() -> List[str]:
    """Return the descriptive names of all individual debt instruments."""
    rows = _fetch_all("SELECT instrument_name FROM instruments ORDER BY instrument_name;")
    return [r[0] for r in rows]


def get_instrument_interest_rate(instrument_name: str) -> float:
    """Lookup the coupon / interest rate (%) for a particular instrument."""
    rate = _fetch_one(
        "SELECT interest_rate FROM instruments WHERE instrument_name = ?;",
        (instrument_name,),
    )
    if rate is None:
        raise ValueError(f"Instrument '{instrument_name}' not found.")
    return float(rate)


def sample_hedging_contracts(limit: int = 3) -> List[Dict[str, Any]]:
    """
    Return a *random* subset (default 3) of hedging contracts.  Purely
    informational – not needed for the main computation.
    """
    rows = _fetch_all(
        "SELECT contract_id, counterparty, notional, maturity FROM hedging_contracts ORDER BY RANDOM() LIMIT ?;",
        (limit,),
    )
    column_names = ["contract_id", "counterparty", "notional", "maturity"]
    return [dict(zip(column_names, row)) for row in rows]

###############################################################################
# End of file                                                                 #
###############################################################################