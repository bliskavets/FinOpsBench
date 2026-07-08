"""tools_augmented.py – Higher-level abstractions over the *augmented* synthetic_finance.db
-----------------------------------------------------------------------
A richer toolbox that allows an agent to *piece together* the answer by
querying:
    1) which discontinued segments exist,
    2) which fiscal years are available for a segment,
    3) individual metric values (e.g. NET_SALES, INCOME_FROM_OPERATIONS),
    4) convenience wrappers for the two key metrics needed to compute the
       operating-income return on sales.

No single helper directly yields the final ratio; the agent must combine at
least two metric-retrieval calls and perform arithmetic to reach the goal.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Optional

# Where the SQLite DB is located (override via env-var when needed)
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal generic helpers (kept private – not reexported via __all__)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Run *read-only* query and return all rows."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: tuple = ()) -> Optional[tuple]:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_discontinued_segments() -> List[str]:
    """Return the names of segments whose *status* is marked as discontinued."""
    rows = _fetchall("SELECT name FROM segments WHERE status = 'discontinued' ORDER BY name;")
    return [r[0] for r in rows]


def get_available_years_for_segment(segment_name: str) -> List[int]:
    """List fiscal years for which *any* metric is stored for the given segment."""
    rows = _fetchall(
        """
        SELECT DISTINCT y.fiscal_year
        FROM financial_values fv
        JOIN segments s ON s.id = fv.segment_id
        JOIN years y   ON y.id = fv.year_id
        WHERE s.name = ?
        ORDER BY y.fiscal_year
        """,
        (segment_name,),
    )
    return [r[0] for r in rows]


def list_metric_codes() -> List[str]:
    """Return all metric *codes* known to the system (e.g. NET_SALES)."""
    rows = _fetchall("SELECT code FROM metrics ORDER BY code;")
    return [r[0] for r in rows]


def get_metric_nice_name(metric_code: str) -> Optional[str]:
    """Translate an internal metric code to its human-friendly label."""
    row = _fetchone("SELECT nice_name FROM metrics WHERE code = ?;", (metric_code,))
    return row[0] if row else None


def get_metric_value(segment_name: str, metric_code: str, year: int) -> Optional[float]:
    """Return the numeric *value* stored for (segment, metric, year).

    All monetary metrics are expressed in *millions of USD* – this is
    consistent with the underlying SEC filing snippet.  Non-monetary metrics
    (e.g. HEADCOUNT) are unit-specific.
    """
    row = _fetchone(
        """
        SELECT fv.value
        FROM financial_values fv
        JOIN segments s  ON s.id  = fv.segment_id
        JOIN metrics  m  ON m.id  = fv.metric_id
        JOIN years    y  ON y.id  = fv.year_id
        WHERE s.name = ? AND m.code = ? AND y.fiscal_year = ?;
        """,
        (segment_name, metric_code, year),
    )
    return row[0] if row else None

# Convenience wrappers focused on the *two* metrics relevant for the task ----

_NET  = "NET_SALES"
_OPS  = "INCOME_FROM_OPERATIONS"


def get_net_sales(segment_name: str, year: int) -> Optional[float]:
    """Return *Net Sales* (in millions USD)."""
    return get_metric_value(segment_name, _NET, year)


def get_income_from_operations(segment_name: str, year: int) -> Optional[float]:
    """Return *Income from Operations* (in millions USD)."""
    return get_metric_value(segment_name, _OPS, year)


# Exported symbol list -------------------------------------------------------
__all__ = [
    "list_discontinued_segments",
    "get_available_years_for_segment",
    "list_metric_codes",
    "get_metric_nice_name",
    "get_metric_value",
    "get_net_sales",
    "get_income_from_operations",
]