"""tools_augmented.py – higher-granularity tool-layer for the augmented
synthetic finance environment.

The database is produced by `synthetic_db_generator_augmented.py` and stores
multi-company, multi-year financial statements.  The tools below expose *narrow*
queries so that an agent must combine several of them (multi-hop reasoning) to
arrive at the desired answer (pro-forma shareholders’ equity for a specific
company/year).

Every callable with a top-level docstring is considered a public *tool* that an
agent may invoke.  Internal helpers (prefixed with “_”) are **not** exposed.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Connection helpers – *not* exposed as tools.
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_DB", "synthetic_finance.db")


def _connect():  # noqa: D401   (simple helper)
    """Return a new SQLite connection to the synthetic finance database."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance DB not found at '{_DB_PATH}'. Did you run the generator?"
        )
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Internal utility functions – NOT exposed as tools.
# ---------------------------------------------------------------------------

def _canonical_metric(metric_or_alias: str, cur: sqlite3.Cursor) -> str:
    """Translate *metric_or_alias* to its canonical metric name.

    If the provided string exists verbatim as a metric, it is accepted.
    Otherwise the `metric_alias` table is consulted.  Raises if no mapping
    can be found.
    """

    metric_or_alias_lc = metric_or_alias.lower().strip()

    # Direct match first.
    cur.execute(
        "SELECT 1 FROM statement_metrics WHERE metric = ? LIMIT 1;", (metric_or_alias_lc,)
    )
    if cur.fetchone():
        return metric_or_alias_lc

    # Try the alias table.
    cur.execute(
        "SELECT metric FROM metric_alias WHERE alias = ?;", (metric_or_alias_lc,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown metric or alias: '{metric_or_alias}'")
    return row[0]


# ---------------------------------------------------------------------------
# PUBLIC TOOLS
# ---------------------------------------------------------------------------


def find_company_id(company_name: str) -> int:
    """Return the `company_id` corresponding to *company_name*.

    Raises an error if the company is not present in the database.  Case-
    insensitive comparison is used to allow for minor name variations.
    """
    conn = _connect()
    cur = conn.cursor()

    cur.execute(
        "SELECT company_id FROM companies WHERE LOWER(name) = LOWER(?);", (company_name,)
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"Company '{company_name}' not found in the database.")
    return int(row[0])


def get_balance_sheet_statement_id(company_id: int, year: int) -> int:
    """Return the *statement_id* of a company's balance-sheet for a given *year*.

    If multiple statements fulfil the criteria the **first** (arbitrary) one is
    returned.  Raises if none found.
    """
    conn = _connect()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT statement_id
        FROM statements
        WHERE company_id = ?
          AND year = ?
          AND LOWER(statement_type) = 'balance sheet'
        LIMIT 1;
        """,
        (company_id, year),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(
            f"No balance-sheet statement for company_id={company_id} in year={year}."
        )
    return int(row[0])


def get_statement_metric_value(
    statement_id: int, metric: str, basis: str = "pro_forma"
) -> float:
    """Retrieve the numeric *value* of *metric* for a given *statement_id* & *basis*.

    Example:  get_statement_metric_value(42, "assets", "pro_forma") → 1623.9
    The *metric* argument may be a canonical name (e.g., "assets") **or** any
    alias registered in the `metric_alias` table (e.g., "total assets").

    Supported `basis` values are "reported" and "pro_forma" (case-insensitive).
    """
    basis_lc = basis.lower().strip()
    if basis_lc not in {"reported", "pro_forma"}:
        raise ValueError("basis must be either 'reported' or 'pro_forma'")

    conn = _connect()
    cur = conn.cursor()

    canonical_metric = _canonical_metric(metric, cur)

    cur.execute(
        """
        SELECT value
        FROM statement_metrics
        WHERE statement_id = ?
          AND metric       = ?
          AND basis        = ?;
        """,
        (statement_id, canonical_metric, basis_lc),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(
            f"Value not found for statement_id={statement_id}, metric='{metric}', basis='{basis}'."
        )
    return float(row[0])


def calculate_equity(assets: float, liabilities: float) -> float:
    """Compute shareholders’ equity (in billions) as *assets – liabilities*."""
    return assets - liabilities

# ---------------------------------------------------------------------------
# Additional (possibly distracting) helper tools – still available.
# ---------------------------------------------------------------------------


def list_available_metrics(statement_id: int) -> List[str]:
    """Return all canonical metrics present for a given statement.

    This helper may be used by an agent to explore the data schema, but it is
    *not* necessary for the optimal solution path.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT DISTINCT metric FROM statement_metrics WHERE statement_id = ?;",
        (statement_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_reported_value(statement_id: int, metric: str) -> float:
    """Return the *reported* basis value of a metric (convenience wrapper)."""
    return get_statement_metric_value(statement_id, metric, basis="reported")
