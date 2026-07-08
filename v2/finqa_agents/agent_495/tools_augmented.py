"""tools_augmented.py

An *augmented* collection of helper tools that sit on top of the richer
SQLite database produced by `synthetic_db_generator_augmented.py`.

The schema is split across several tables – therefore, retrieving the
information required to answer a seemingly simple question involves
multiple hops.  The tools below intentionally expose **partial** pieces
of the puzzle so that an agent must combine them.

Database location
-----------------
The SQLite DB path defaults to `synthetic_finance.db`.  It can be
overridden at runtime via the environment variable `FINANCE_DB_PATH`.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Optional, Dict

# ---------------------------------------------------------------------------
# Internal helper – obtain *read-only* connection
# ---------------------------------------------------------------------------

def _get_db_connection():
    db_path = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"Database file '{db_path}' not found. Did you run the augmented generator?"
        )
    # immutable=1 → read-only (ignored by older SQLite versions, acceptable here)
    return sqlite3.connect(f"file:{db_path}?immutable=1", uri=True)

# ---------------------------------------------------------------------------
# Public tools (deliberately granular)
# ---------------------------------------------------------------------------


def get_company_id(company_name: str) -> Optional[int]:
    """Return the *company_id* for a given exact company name.

    Example: ``get_company_id("Humana Inc.")`` → 1
    """
    with _get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM companies WHERE name = ?
            """,
            (company_name,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_declaration_ids(company_id: int, record_date: str) -> List[int]:
    """Return all *declaration_id* values that match the company and record date."""
    with _get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM dividend_declarations
            WHERE company_id = ? AND record_date = ?
            """,
            (company_id, record_date),
        )
        return [row[0] for row in cur.fetchall()]


def get_per_share_from_declaration(declaration_id: int) -> Optional[float]:
    """Return the per-share dividend (USD) for a given *declaration_id*."""
    with _get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT per_share FROM dividend_declarations WHERE id = ?
            """,
            (declaration_id,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_payment_info(declaration_id: int) -> Optional[Dict[str, float]]:
    """Return a dict with ``payment_date`` and ``aggregate_million`` for the declaration.

    The dictionary keys are:
      • ``payment_date``      – ISO-8601 string (YYYY-MM-DD)
      • ``aggregate_million`` – float (USD *millions*)
    """
    with _get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT payment_date, aggregate_million
            FROM dividend_payments
            WHERE declaration_id = ?
            """,
            (declaration_id,),
        )
        row = cur.fetchone()
        if row:
            return {"payment_date": row[0], "aggregate_million": row[1]}
        return None

# ---------------------------------------------------------------------------
# Generic finance math utility
# ---------------------------------------------------------------------------

def calculate_number_of_stockholders(per_share_usd: float, aggregate_million_usd: float) -> int:
    """Convert per-share & aggregate amounts into **millions of shares** (rounded).

    shares = (aggregate_million × 1_000_000) / per_share
    shares_million = shares / 1_000_000
    Result is rounded to the nearest whole million (int).
    """
    if per_share_usd <= 0:
        raise ValueError("Per-share dividend must be positive.")
    total_usd = aggregate_million_usd * 1_000_000
    shares = total_usd / per_share_usd
    return int(round(shares / 1_000_000))

# ---------------------------------------------------------------------------
# Distraction / convenience helpers (not needed for the shortest plan)
# ---------------------------------------------------------------------------

def list_recent_record_dates(company_id: int, limit: int = 10) -> List[str]:
    """Return up to *limit* most recent record dates for a company (descending)."""
    with _get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT record_date FROM dividend_declarations
            WHERE company_id = ?
            ORDER BY record_date DESC
            LIMIT ?
            """,
            (company_id, limit),
        )
        return [row[0] for row in cur.fetchall()]
