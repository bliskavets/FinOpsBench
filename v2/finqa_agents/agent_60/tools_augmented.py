"""tools_augmented.py
-------------------------------------------------
A richer set of helper functions ("tools") that sit on top of the augmented
SQLite database produced by `synthetic_db_generator_augmented.py`.  These tools
are thin wrappers around SQL queries and simple numeric utilities.  They are
intended to be composed by an agent in order to navigate from high-level
business concepts (company → security → yearly fair values) down to the raw
numbers needed to answer the question.

IMPORTANT:  None of these tools by itself yields the final answer.  An agent
must call several of them in the correct order (multi-hop reasoning) to obtain
all intermediate facts and then compute the percentage change.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

# ---------------------------------------------------------------------------
# Module-level constants -----------------------------------------------------
# ---------------------------------------------------------------------------

# Default location of the augmented synthetic database.  Callers can override
# via the optional ``db_path`` parameter if necessary.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Connection helper ----------------------------------------------------------
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a *new* SQLite connection to the finance database (read-only)."""
    path = Path(db_path or DB_PATH).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(
            f"Database file not found at {path}. Did you run the DB generator?"
        )
    # `check_same_thread=False` so the same connection can be re-used by
    # multi-threaded agents if needed.
    return sqlite3.connect(str(path), check_same_thread=False)

# ---------------------------------------------------------------------------
# Company-level tools --------------------------------------------------------
# ---------------------------------------------------------------------------

def list_companies(db_path: Optional[str] = None) -> List[str]:
    """Return **all** company names present in the database."""
    with _get_connection(db_path) as conn:
        cur = conn.execute("SELECT name FROM companies ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_company_id(company_name: str, db_path: Optional[str] = None) -> int:
    """Translate a company **name** to its internal numeric identifier.

    Raises
    ------
    ValueError
        If the company name does not exist in the database.
    """
    with _get_connection(db_path) as conn:
        cur = conn.execute(
            "SELECT company_id FROM companies WHERE name = ?;", (company_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Company '{company_name}' not found in database.")
        return int(row[0])

# ---------------------------------------------------------------------------
# Security-level tools -------------------------------------------------------
# ---------------------------------------------------------------------------

def list_company_securities(
    company_id: int,
    *,
    category: Optional[str] = None,
    reporting_level: Optional[int] = None,
    db_path: Optional[str] = None,
) -> List[Tuple[int, str, str, int]]:
    """Return securities for a given *company*.

    Parameters
    ----------
    company_id : int
        Internal ID of the company (obtainable via :pyfunc:`get_company_id`).
    category : str, optional
        If provided, filter securities by their ``category`` (e.g., "ARS").
    reporting_level : int, optional
        If provided, filter by the fair-value hierarchy level (1, 2 or 3).

    Returns
    -------
    list[tuple]
        Each tuple is ``(security_id, name, category, reporting_level)``.
    """
    where_clauses = ["company_id = ?"]
    params: List[Any] = [company_id]

    if category is not None:
        where_clauses.append("category = ?")
        params.append(category)
    if reporting_level is not None:
        where_clauses.append("reporting_level = ?")
        params.append(reporting_level)

    sql = """
        SELECT security_id, name, category, reporting_level
        FROM securities
        WHERE """ + " AND ".join(where_clauses) + " ORDER BY name;"

    with _get_connection(db_path) as conn:
        cur = conn.execute(sql, params)
        return [tuple(row) for row in cur.fetchall()]


def list_securities_by_category(
    category: str, *, db_path: Optional[str] = None
) -> List[Tuple[int, str, int]]:
    """Return *all* securities (across companies) in a given ``category``.

    Each tuple is ``(security_id, name, reporting_level)``.
    """
    with _get_connection(db_path) as conn:
        cur = conn.execute(
            """
            SELECT security_id, name, reporting_level
            FROM securities
            WHERE category = ?
            ORDER BY name;
            """,
            (category,),
        )
        return [tuple(row) for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# Fair-value tools -----------------------------------------------------------
# ---------------------------------------------------------------------------

def get_security_fair_value(
    security_id: int,
    year: int,
    *,
    db_path: Optional[str] = None,
) -> float:
    """Return the year-end *fair value* (in millions USD) for a security."""
    with _get_connection(db_path) as conn:
        cur = conn.execute(
            """
            SELECT fair_value
            FROM security_fair_values
            WHERE security_id = ? AND year = ?;
            """,
            (security_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No fair-value data for security_id={security_id} year={year}."
            )
        return float(row[0])


def get_company_yearly_fair_value_sum(
    company_id: int,
    year: int,
    *,
    reporting_level: Optional[int] = None,
    db_path: Optional[str] = None,
) -> float:
    """Aggregate fair value across **all** securities of a company for a year.

    This can serve as a *decoy* tool; it's *not* needed for the main answer but
    may lure an inattentive agent.
    """
    where = ["s.company_id = ?", "fv.year = ?"]
    params: List[Any] = [company_id, year]
    if reporting_level is not None:
        where.append("s.reporting_level = ?")
        params.append(reporting_level)

    sql = (
        """
        SELECT SUM(fv.fair_value)
        FROM securities AS s
        JOIN security_fair_values AS fv USING (security_id)
        WHERE """
        + " AND ".join(where)
        + ";"
    )
    with _get_connection(db_path) as conn:
        cur = conn.execute(sql, params)
        result = cur.fetchone()[0]
        if result is None:
            raise ValueError(
                "No matching fair-value rows for the specified filters/parameters."
            )
        return float(result)

# ---------------------------------------------------------------------------
# Utility / math tools -------------------------------------------------------
# ---------------------------------------------------------------------------

def calculate_percent_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from ``old_value`` to ``new_value``.

    The formula is (new ‑ old) / old × 100.  Returns a *signed* percentage.
    """
    if old_value == 0:
        raise ValueError("Cannot compute percent change from zero base value.")
    return (new_value - old_value) / old_value * 100

# ---------------------------------------------------------------------------
# Convenience: string formatting --------------------------------------------
# ---------------------------------------------------------------------------

def format_percentage(value: float, digits: int = 2) -> str:
    """Return a human-readable percentage string, e.g., ``-6.25%``."""
    return f"{value:.{digits}f}%"  # noqa: WPS323
