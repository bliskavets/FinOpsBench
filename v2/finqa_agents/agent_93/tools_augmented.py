"""tools_augmented.py

Extended set of high-level helper functions for the *augmented* synthetic_finance.db
schema created by synthetic_db_generator_augmented.py.

The idea is to give an agent a rich – but not raw-SQL – interface that makes the
solution reachable only after multiple reasoning/tool-calling hops.  Several
secondary (distractor) helpers are also exposed so that the correct path is not
immediately obvious.
"""

from typing import List, Tuple, Union
import sqlite3

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper utilities --------------------------------------------------
# ---------------------------------------------------------------------------

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows


def _fetch_one(query: str, params: Tuple = ()) -> Tuple:
    rows = _fetch_all(query, params)
    if not rows:
        raise ValueError(f"No result for query: {query} with params {params}")
    return rows[0]

# ---------------------------------------------------------------------------
# Public TOOL FUNCTIONS ------------------------------------------------------
# ---------------------------------------------------------------------------

def list_business_segments() -> List[str]:
    """Return **segment_id** values for every business segment in the DB."""
    rows = _fetch_all("SELECT segment_id FROM segments ORDER BY segment_id;")
    return [r[0] for r in rows]


def search_segments_by_name(keyword: str) -> List[Tuple[str, str]]:
    """Loose search of segments whose *display_name* contains the given keyword
    (case-insensitive).  Returns list of tuples (segment_id, display_name).
    Useful when the agent knows the human-readable name but not the canonical id.
    """
    like = f"%{keyword.lower()}%"
    rows = _fetch_all(
        """
        SELECT segment_id, display_name
        FROM segments
        WHERE lower(display_name) LIKE ?
        ORDER BY segment_id;
        """,
        (like,),
    )
    return rows


def list_metrics_for_segment(segment_id: str, year: int) -> List[str]:
    """Return all metric codes available for the given segment and year."""
    rows = _fetch_all(
        """
        SELECT metric_code
        FROM financial_metrics
        WHERE segment_id = ? AND year = ?
        ORDER BY metric_code;
        """,
        (segment_id, year),
    )
    return [r[0] for r in rows]


def get_metric_value(segment_id: str, year: int, metric_code: str) -> float:
    """Return *value_millions* for the specified metric (e.g. "NET_SALES")."""
    row = _fetch_one(
        """
        SELECT value_millions
        FROM financial_metrics
        WHERE segment_id = ? AND year = ? AND metric_code = ?;
        """,
        (segment_id, year, metric_code),
    )
    return float(row[0])


def list_available_top_n_values(segment_id: str, year: int) -> List[int]:
    """List the distinct *top_n* levels (e.g., 3, 5, 10) recorded for a segment
    and year in *segment_top_customers_share*."""
    rows = _fetch_all(
        """
        SELECT DISTINCT top_n
        FROM segment_top_customers_share
        WHERE segment_id = ? AND year = ?
        ORDER BY top_n;
        """,
        (segment_id, year),
    )
    return [int(r[0]) for r in rows]


def get_top_customers_share_percent(segment_id: str, year: int, top_n: int) -> float:
    """Return the percentage (0-100) of net sales attributable to the *top_n*
    customers for the given segment and year."""
    row = _fetch_one(
        """
        SELECT share_pct
        FROM segment_top_customers_share
        WHERE segment_id = ? AND year = ? AND top_n = ?;
        """,
        (segment_id, year, top_n),
    )
    return float(row[0])

# ---------------------------------------------------------------------------
# Convenience helpers (can be used but not strictly required) --------------
# ---------------------------------------------------------------------------

def compute_sales_amount(net_sales_millions: Union[int, float], share_percent: float) -> int:
    """Utility to calculate the dollar amount (in millions) corresponding to
    *share_percent* of *net_sales_millions*, rounded to the nearest million."""
    return round(float(net_sales_millions) * share_percent / 100.0)


# Distractor: customer group absolute sales ----------------------------------

def get_customer_group_sales(segment_id: str, year: int, group_id: str) -> float:
    """Return *sales_millions* for a given customer group (e.g., "DISTRIBUTORS").
    This data is **not** needed for the target question but can lure the agent
    into a less useful path.
    """
    row = _fetch_one(
        """
        SELECT sales_millions
        FROM segment_customer_group_stats
        WHERE segment_id = ? AND year = ? AND group_id = ?;
        """,
        (segment_id, year, group_id),
    )
    return float(row[0])
