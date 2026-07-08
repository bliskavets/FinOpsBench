"""
-------------------------------------------------------------------------------
 tools_augmented.py
-------------------------------------------------------------------------------
A richer collection of tools that sit on top of the augmented SQLite database
built by `synthetic_db_generator_augmented.py`.  The tools purposely expose
small, orthogonal pieces of data so that an agent must chain *multiple* calls
(multi-hop reasoning) to obtain the two figures – fair value and cost basis –
needed to answer the target question.

The schema is:
    investments(id, name, sector, country)
    investment_metrics(id, investment_id, year, metric_name, metric_value_millions)

No tool gives the final answer directly.  Several distraction tools are also
included (e.g., metadata look-ups) so that naïve agents might stray.
-------------------------------------------------------------------------------
"""
from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional, Tuple

DB_PATH = "synthetic_finance.db"  # Default location created by the generator

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Return *all* rows for the supplied query."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Return a *single* row (or None)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


def _get_investment_id(name: str) -> Optional[int]:
    """Translate canonical investment *name* ➔ *id*.  Case/space insensitive."""
    row = _fetch_one(
        """
        SELECT id FROM investments
        WHERE lower(trim(name)) = lower(trim(?));
        """,
        (name,),
    )
    return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------

def list_all_investments() -> List[str]:
    """Return alphabetical list of *all* investment names stored in the DB."""
    rows = _fetch_all("SELECT name FROM investments ORDER BY name ASC;")
    return [r[0] for r in rows]


def search_investments_by_substring(substring: str) -> List[str]:
    """Case-insensitive substring search across investment names."""
    like = f"%{substring.lower()}%"
    rows = _fetch_all(
        """
        SELECT name FROM investments
        WHERE lower(name) LIKE ? ORDER BY name;
        """,
        (like,),
    )
    return [r[0] for r in rows]


def get_investment_metadata(name: str) -> Optional[Dict[str, str]]:
    """Return dictionary with sector and country for the given investment."""
    row = _fetch_one(
        """
        SELECT sector, country FROM investments
        WHERE lower(trim(name)) = lower(trim(?));
        """,
        (name,),
    )
    if row is None:
        return None
    return {"sector": row[0], "country": row[1]}


def list_years_available(investment_name: str) -> List[int]:
    """Enumerate all years for which *any* metric exists for the investment."""
    inv_id = _get_investment_id(investment_name)
    if inv_id is None:
        return []
    rows = _fetch_all(
        "SELECT DISTINCT year FROM investment_metrics WHERE investment_id = ? ORDER BY year;",
        (inv_id,),
    )
    return [r[0] for r in rows]


def list_metrics_for_investment_year(investment_name: str, year: int) -> List[str]:
    """List all metric names that are stored for the specific investment/year."""
    inv_id = _get_investment_id(investment_name)
    if inv_id is None:
        return []
    rows = _fetch_all(
        """
        SELECT DISTINCT metric_name FROM investment_metrics
        WHERE investment_id = ? AND year = ? ORDER BY metric_name;
        """,
        (inv_id, year),
    )
    return [r[0] for r in rows]


def get_metric_value_millions(investment_name: str, year: int, metric_name: str) -> Optional[float]:
    """Return the numeric value (in millions) for the requested metric."""
    inv_id = _get_investment_id(investment_name)
    if inv_id is None:
        return None
    row = _fetch_one(
        """
        SELECT metric_value_millions FROM investment_metrics
        WHERE investment_id = ? AND year = ? AND metric_name = ?;
        """,
        (inv_id, year, metric_name),
    )
    return None if row is None else row[0]


def compute_ratio(numerator: float, denominator: float, precision: int = 2) -> str:
    """Utility to safely compute and *format* a ratio to the given precision."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing ratio.")
    ratio = numerator / denominator
    return f"{ratio:.{precision}f}"


# --------------------- Distraction / ancillary tools ------------------------

def list_investments_by_country(country: str) -> List[str]:
    """Return the names of investments domiciled in the specified *country*."""
    rows = _fetch_all(
        """
        SELECT name FROM investments
        WHERE lower(country) = lower(trim(?)) ORDER BY name;
        """,
        (country,),
    )
    return [r[0] for r in rows]


def top_n_investments_by_metric(year: int, metric_name: str, n: int = 3) -> List[Tuple[str, float]]:
    """Return the *n* investments with the highest value for the given metric/year."""
    rows = _fetch_all(
        """
        SELECT i.name, m.metric_value_millions AS val
        FROM investment_metrics m
        JOIN investments i ON i.id = m.investment_id
        WHERE m.year = ? AND m.metric_name = ?
        ORDER BY val DESC LIMIT ?;
        """,
        (year, metric_name, n),
    )
    return rows
