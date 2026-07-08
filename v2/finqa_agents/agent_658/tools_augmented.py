"""tools_augmented.py
Extended tool-set operating on the augmented synthetic_finance.db.
These abstractions are the *only* interface an agent is allowed to use in
order to retrieve information from the database.  They intentionally expose
just enough functionality to solve the target problem while also offering a
handful of distractor capabilities that are not required for the core task.

All monetary amounts are expressed in USD thousands, mirroring the original
scenario description.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Dict, Optional
from pathlib import Path

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent) --------------------------------
# ---------------------------------------------------------------------------

_DB_PATH: Path = Path("synthetic_finance.db")


def _get_ro_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* SQLite connection to the synthetic DB."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file {_DB_PATH} was not found. Make sure the generator was executed."
        )
    # `uri=True` is required for the read-only flag to work
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Public tool functions ------------------------------------------------------
# ---------------------------------------------------------------------------


def list_supported_transaction_types() -> List[str]:
    """Return the list of *transaction-type* codes present in the DB.

    Examples
    --------
    >>> list_supported_transaction_types()[:2]
    ['INIT', 'INC']
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT code FROM txn_type_lookup ORDER BY code")
        return [row[0] for row in cur.fetchall()]


def get_transaction_amount(year: int, txn_type_code: str) -> int:
    """Retrieve the amount (signed) for a given *txn_type* in *year*.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2011)
    txn_type_code : str
        One of the codes returned by :pyfunc:`list_supported_transaction_types`.

    Returns
    -------
    int
        Monetary amount (USD thousands).  A negative value represents a
        decrease in the allowance.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT vt.amount
            FROM valuation_transaction vt
            JOIN calendar_year y ON y.id = vt.year_id
            WHERE y.year = ? AND vt.txn_type = ?
            """,
            (year, txn_type_code),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No transaction of type '{txn_type_code}' recorded for year {year}."
            )
        return int(row[0])


def compute_year_end_balance(year: int) -> int:
    """Compute the *closing* valuation-allowance balance for *year*.

    The function first looks for a row with ``txn_type = 'FINAL'``.  If such a
    row exists, the stored amount is returned.  Otherwise, the balance is
    derived as `INIT + INC + DEC` using the component transactions.
    """
    try:
        final = get_transaction_amount(year, "FINAL")
        return final
    except ValueError:
        pass  # fall back to manual aggregation

    required_components = ["INIT", "INC", "DEC"]
    amounts: List[int] = []
    for code in required_components:
        amounts.append(get_transaction_amount(year, code))
    return sum(amounts)


def compute_percentage_change(start_value: int, end_value: int) -> float:
    """Calculate the percentage change from *start_value* → *end_value*.

    The returned value is **negative** when the allowance decreased.
    Rounded formatting is left to the caller.
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero.")
    return (end_value - start_value) / start_value * 100.0


# ----------------------------- Distractor tool -----------------------------


def get_other_financial_metric(year: int, metric_name: str) -> float:  # pragma: no cover
    """Fetch a *non-essential* metric (noise) for the specified year.

    This tool is totally unrelated to the valuation-allowance calculation and
    is provided solely to increase the search space for the agent.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ofm.metric_value
            FROM other_financial_metric ofm
            JOIN calendar_year y ON y.id = ofm.year_id
            WHERE y.year = ? AND ofm.metric_name = ?
            """,
            (year, metric_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Metric '{metric_name}' is not recorded for calendar year {year}."
            )
        return float(row[0])
