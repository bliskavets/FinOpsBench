"""tools_augmented.py
Extended toolset built on top of the augmented synthetic finance database
(created by synthetic_db_generator_augmented.py).

The objective behind this module is two-fold:
1. Supply all atomic operations that are strictly required to compute the
   percentage change between the low and high share prices for a specific
   quarter – the task an agent ultimately has to accomplish.
2. Provide a handful of additional, potentially distracting utilities so that
   naïve tool-selection strategies can be led down longer or wrong routes.  All
   tools have truthful semantics; some are just irrelevant for the benchmark
   question.

Every function that is intended to be callable by an agent is documented with a
concise docstring explaining the observable behaviour (no implementation
internals).  Internal helpers start with an underscore and MUST NOT be exposed
in the system prompt or by the agent framework.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT tools – do NOT expose them via the agent interface)
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    """Return a new SQLite connection to the shared synthetic DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "synthetic_finance.db not found. Did you run the DB generator?"
        )
    # `check_same_thread=False` is a safe default for quick toy environments.
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def _get_company_id(conn: sqlite3.Connection, company_name: str) -> int:
    row = conn.execute(
        """
        SELECT id FROM companies
        WHERE UPPER(name) = UPPER(?)
        """,
        (company_name,),
    ).fetchone()
    if row is None:
        raise ValueError(f"Company '{company_name}' not found in database.")
    return row[0]


def _get_share_class_id(conn: sqlite3.Connection, company_id: int, symbol: str) -> int:
    row = conn.execute(
        """
        SELECT id FROM share_classes
        WHERE company_id = ? AND UPPER(class_symbol) = UPPER(?)
        """,
        (company_id, symbol),
    ).fetchone()
    if row is None:
        raise ValueError(
            f"Share class '{symbol}' for company_id={company_id} not found."
        )
    return row[0]


# ---------------------------------------------------------------------------
# Public tools (the agent is allowed to call the functions below)
# ---------------------------------------------------------------------------

# --- Discovery helpers ------------------------------------------------------

def list_companies() -> List[str]:
    """Return the full, alphabetically sorted list of company names that have
    any data stored in the database.
    """
    with _connect() as conn:
        rows = conn.execute("SELECT name FROM companies ORDER BY name").fetchall()
    return [r[0] for r in rows]


def list_share_classes(company_name: str) -> List[str]:
    """Return the list of share-class symbols (e.g. ['A', 'B']) that exist for
    the specified *company_name*.
    """
    with _connect() as conn:
        company_id = _get_company_id(conn, company_name)
        rows = conn.execute(
            """SELECT class_symbol FROM share_classes
            WHERE company_id = ? ORDER BY class_symbol""",
            (company_id,),
        ).fetchall()
    return [r[0] for r in rows]


def list_quarter_descriptions(company_name: str, year: int) -> List[str]:
    """Return textual descriptions of all quarters for *company_name* during
    the given fiscal *year*.  The descriptions preserve the capitalisation as
    stored in the DB (e.g. "quarter ended June 30").
    """
    with _connect() as conn:
        company_id = _get_company_id(conn, company_name)
        row = conn.execute(
            "SELECT id FROM fiscal_years WHERE company_id = ? AND year = ?",
            (company_id, year),
        ).fetchone()
        if row is None:
            raise ValueError(
                f"No fiscal-year data for company '{company_name}' in {year}."
            )
        fy_id = row[0]
        rows = conn.execute(
            """
            SELECT description FROM quarters
            WHERE fiscal_year_id = ?
            ORDER BY quarter_number
            """,
            (fy_id,),
        ).fetchall()
    return [r[0] for r in rows]

# --- Core price retrieval ---------------------------------------------------


def get_quarter_price_high(
    company_name: str, share_class_symbol: str, year: int, quarter_description: str
) -> float:
    """Return the *high* share price observed for the given identifiers.

    All parameters are case-insensitive.
    """
    with _connect() as conn:
        company_id = _get_company_id(conn, company_name)
        sc_id = _get_share_class_id(conn, company_id, share_class_symbol)
        # locate fiscal year & quarter
        q_row = conn.execute(
            """
            SELECT q.id
            FROM quarters q
              JOIN fiscal_years fy ON fy.id = q.fiscal_year_id
            WHERE fy.company_id = ?
              AND fy.year = ?
              AND LOWER(q.description) = LOWER(?)
            """,
            (company_id, year, quarter_description),
        ).fetchone()
        if q_row is None:
            raise ValueError("Quarter description not found with given parameters.")
        quarter_id = q_row[0]
        row = conn.execute(
            """
            SELECT high FROM quarter_price_stats
            WHERE share_class_id = ? AND quarter_id = ?
            """,
            (sc_id, quarter_id),
        ).fetchone()
        if row is None:
            raise ValueError("High price not stored for supplied identifiers.")
    return row[0]


def get_quarter_price_low(
    company_name: str, share_class_symbol: str, year: int, quarter_description: str
) -> float:
    """Return the *low* share price for the given identifiers (see sibling high-tool)."""
    with _connect() as conn:
        company_id = _get_company_id(conn, company_name)
        sc_id = _get_share_class_id(conn, company_id, share_class_symbol)
        q_row = conn.execute(
            """
            SELECT q.id
            FROM quarters q
              JOIN fiscal_years fy ON fy.id = q.fiscal_year_id
            WHERE fy.company_id = ?
              AND fy.year = ?
              AND LOWER(q.description) = LOWER(?)
            """,
            (company_id, year, quarter_description),
        ).fetchone()
        if q_row is None:
            raise ValueError("Quarter description not found with given parameters.")
        quarter_id = q_row[0]
        row = conn.execute(
            """
            SELECT low FROM quarter_price_stats
            WHERE share_class_id = ? AND quarter_id = ?
            """,
            (sc_id, quarter_id),
        ).fetchone()
        if row is None:
            raise ValueError("Low price not stored for supplied identifiers.")
    return row[0]

# --- Numerical helper (pure Python, DB-independent) -------------------------

def compute_percentage_change(from_value: float, to_value: float, decimal_places: int = 1) -> float:
    """Return the percentage change from *from_value* to *to_value* rounded to the
    requested number of decimal places (default 1)."""
    if from_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from 0 base value.")
    pct = (to_value - from_value) / from_value * 100.0
    return round(pct, decimal_places)

# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (truthful but irrelevant for the benchmark)
# ---------------------------------------------------------------------------


def get_yearly_peak_price(company_name: str, share_class_symbol: str, year: int) -> float:
    """Return the single highest *high* price recorded for *share_class_symbol*
    across all quarters in *year*.
    """
    with _connect() as conn:
        company_id = _get_company_id(conn, company_name)
        sc_id = _get_share_class_id(conn, company_id, share_class_symbol)
        row = conn.execute(
            """
            SELECT MAX(qps.high)
            FROM quarter_price_stats qps
            JOIN quarters q   ON q.id  = qps.quarter_id
            JOIN fiscal_years fy ON fy.id = q.fiscal_year_id
            WHERE fy.company_id = ? AND fy.year = ? AND qps.share_class_id = ?
            """,
            (company_id, year, sc_id),
        ).fetchone()
    return row[0] if row and row[0] is not None else 0.0


def get_noise_metric(company_name: str, metric_name: str) -> float:
    """Return a dummy metric for *company_name*.  The value is unrelated to the
    pricing question and is provided to create additional branches in the tool
    graph.  *metric_name* is ignored apart from being echoed in the exception
    when called for an unknown company.
    """
    import random, math

    if company_name.lower() not in (n.lower() for n in list_companies()):
        raise ValueError(f"Unknown company '{company_name}'.")
    # pseudo-deterministic but irrelevant value
    rng = abs(hash((company_name.lower(), metric_name))) % 10_000
    return round(math.log1p(rng) * random.uniform(0.8, 1.2), 3)
