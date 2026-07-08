"""
High-level toolkit for the *augmented* synthetic finance database
---------------------------------------------------------------
The database is produced by **synthetic_db_generator_augmented.py** and has the
following (simplified) ER layout:

investments (id  PK,  name TEXT, category TEXT)
    └── transactions (id PK, investment_id FK, fiscal_year, tx_type)
            └── transaction_metrics (id PK, transaction_id FK, metric, amount_million)

The goal of this wrapper is to expose *business-level* primitives while hiding
raw SQL from the agent.  The functions purposely provide only **atomic** pieces
of information so that multi-hop reasoning is required.

Every public function is considered a *tool* that an agent may call.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import List, Optional

###############################################################################
# Internal helpers (NOT exposed)                                              #
###############################################################################

_DEFAULT_DB_PATH = "synthetic_finance.db"


def _db_path() -> str:
    """Resolve the SQLite file path, honouring the *SYNTHETIC_DB_PATH* env var."""
    return os.getenv("SYNTHETIC_DB_PATH", _DEFAULT_DB_PATH)


def _ro_connection() -> sqlite3.Connection:
    """Open *read-only* SQLite connection so that tools cannot mutate data."""
    uri = f"file:{Path(_db_path()).as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetch_all(query: str, params: tuple = ()) -> list[sqlite3.Row]:
    with _ro_connection() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetch_one(query: str, params: tuple = ()) -> Optional[sqlite3.Row]:
    rows = _fetch_all(query, params)
    return rows[0] if rows else None

###############################################################################
# Public tools                                                                #
###############################################################################


def search_investments(keyword: str) -> List[int]:
    """Return **ids** of investments whose *name* contains the keyword (case-insensitive)."""
    rows = _fetch_all(
        "SELECT id FROM investments WHERE LOWER(name) LIKE ? ORDER BY id",
        (f"%{keyword.lower()}%",),
    )
    return [row["id"] for row in rows]


def get_investment_name(investment_id: int) -> Optional[str]:
    """Return human-readable *name* of the investment, or **None** if unknown."""
    row = _fetch_one("SELECT name FROM investments WHERE id = ?", (investment_id,))
    return None if row is None else str(row["name"])


def list_investment_transactions(investment_id: int, fiscal_year: Optional[int] = None) -> List[int]:
    """Return transaction ids for a given investment.

    If *fiscal_year* is provided, the list is filtered accordingly.
    """
    if fiscal_year is None:
        rows = _fetch_all(
            "SELECT id FROM transactions WHERE investment_id = ? ORDER BY id",
            (investment_id,),
        )
    else:
        rows = _fetch_all(
            "SELECT id FROM transactions WHERE investment_id = ? AND fiscal_year = ? ORDER BY id",
            (investment_id, fiscal_year),
        )
    return [row["id"] for row in rows]


def get_transaction_metric(transaction_id: int, metric: str) -> Optional[float]:
    """Return the *amount_million* for the specified metric name (e.g. 'proceeds')."""
    row = _fetch_one(
        "SELECT amount_million FROM transaction_metrics WHERE transaction_id = ? AND metric = ?",
        (transaction_id, metric.lower()),
    )
    return None if row is None else float(row["amount_million"])


def list_metrics_for_transaction(transaction_id: int) -> List[str]:
    """Return the list of *metric* names available for the transaction (debug / exploration)."""
    rows = _fetch_all(
        "SELECT DISTINCT metric FROM transaction_metrics WHERE transaction_id = ? ORDER BY metric",
        (transaction_id,),
    )
    return [row["metric"] for row in rows]


def convert_to_percentage(numerator: float, denominator: float, decimals: int = 1) -> Optional[str]:
    """Utility – Express *numerator/denominator* as a percentage string (e.g. '93.4%')."""
    if denominator == 0:
        return None
    pct = (numerator / denominator) * 100.0
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(pct)

###############################################################################
# (Potentially misleading) supplementary tools                                #
###############################################################################

def get_total_expenses_for_investment(investment_id: int, fiscal_year: int) -> Optional[float]:
    """Return *expenses* metric aggregated across all transactions.

    NOTE: Not required for the Clearwire percentage calculation but included to
    increase the branching factor for tool selection.
    """
    rows = _fetch_all(
        """
        SELECT SUM(tm.amount_million) AS total
        FROM transactions  AS tr
        JOIN transaction_metrics AS tm ON tm.transaction_id = tr.id
        WHERE tr.investment_id = ? AND tr.fiscal_year = ? AND tm.metric = 'expenses'
        """,
        (investment_id, fiscal_year),
    )
    val = rows[0]["total"]
    return None if val is None else float(val)
