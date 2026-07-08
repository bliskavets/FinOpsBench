"""tools_augmented.py
Augmented toolset that exposes *controlled* access to the richer v2 schema
created by `synthetic_db_generator_augmented.py`.

Every tool is a thin, well-documented wrapper around SQL queries and is meant
for use by autonomous agents.  The design purposefully decomposes the path to
answering our question (total current assets acquired for fiscal-year 2011)
into multiple hops.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple, Union

# ---------------------------------------------------------------------------
# CONSTANTS / UTILITIES ------------------------------------------------------
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # Default location of the augmented DB


def _get_conn(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return a sqlite3 connection with FK constraints enforced."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# ---------------------------------------------------------------------------
# PUBLIC TOOLS ---------------------------------------------------------------
# ---------------------------------------------------------------------------


def list_all_classification_codes() -> List[str]:
    """Return every classification *code* known to the DB (e.g. ["CA", "NCA", …])."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT code FROM classifications ORDER BY code;")
    codes = [row[0] for row in cur.fetchall()]
    conn.close()
    return codes


def get_classification_info(code: str) -> Dict[str, str]:
    """Given a classification code (e.g. "CA"), return a dict with its metadata.

    Example return value:
        {"code": "CA", "description": "current_asset"}
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT code, description
        FROM classifications
        WHERE code = ?
        LIMIT 1;
        """,
        (code,),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        raise ValueError(f"Classification code not found: {code}")
    return {"code": row[0], "description": row[1]}


def get_assets_under_classification(code: str) -> List[str]:
    """Return *asset names* that belong to the given classification code.

    Parameters
    ----------
    code : str
        Classification code, e.g. "CA" for current assets.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT a.name
        FROM assets AS a
        JOIN classifications AS c ON a.classification_id = c.id
        WHERE c.code = ?
        ORDER BY a.id;
        """,
        (code,),
    )
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def list_available_years() -> List[int]:
    """Return every distinct fiscal year present in the monetary_values table."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT fiscal_year FROM monetary_values ORDER BY fiscal_year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_asset_amount_for_year(asset_name: str, fiscal_year: int) -> Union[int, None]:
    """Return the amount (in millions) for a given asset & fiscal year.

    Returns `None` if no such record exists.  Negative values represent credit
    balances (e.g. liabilities).
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT mv.amount_millions
        FROM monetary_values AS mv
        JOIN assets AS a     ON mv.asset_id = a.id
        WHERE a.name = ?
          AND mv.fiscal_year = ?
        LIMIT 1;
        """,
        (asset_name, fiscal_year),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# EXTRA (Distractor) TOOLS ---------------------------------------------------
# ---------------------------------------------------------------------------


def get_asset_amount_trend(asset_name: str) -> List[Tuple[int, int]]:
    """Return a list of (year, amount) tuples for the requested asset.

    This helper can mislead an agent into analysing trends that are irrelevant
    to the target question, but it may nonetheless be useful for broader
    reasoning.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT fiscal_year, amount_millions
        FROM monetary_values AS mv
        JOIN assets AS a ON mv.asset_id = a.id
        WHERE a.name = ?
        ORDER BY fiscal_year;
        """,
        (asset_name,),
    )
    rows = cur.fetchall()
    conn.close()
    return [(int(year), int(amount)) for year, amount in rows]


def get_total_liabilities_for_year(fiscal_year: int) -> int:
    """Return the *aggregate* amount (in millions) classified as liabilities for a year.

    Provided mainly as a distractor – not necessary for answering the primary
    question.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT SUM(mv.amount_millions)
        FROM monetary_values AS mv
        JOIN assets         AS a ON mv.asset_id = a.id
        JOIN classifications AS c ON a.classification_id = c.id
        WHERE c.code = 'L' AND mv.fiscal_year = ?;
        """,
        (fiscal_year,),
    )
    total = cur.fetchone()[0] or 0
    conn.close()
    return int(total)
