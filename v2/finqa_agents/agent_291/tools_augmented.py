import sqlite3
import os
from typing import List, Dict, Any

"""
High-level helper layer over the augmented synthetic database produced by
`synthetic_db_generator_augmented.py`.

The helpers deliberately expose only purpose-specific read-only functions – no
raw SQL – so that a reasoning agent must decide which helper(s) to call and in
what order to arrive at the final answer.

Key facts hidden inside the DB that an agent might want to extract:
• The *segment id* that corresponds to the textual name "Home and Networks Mobility".
• The *net_sales_million* value for that segment and the year 2008.
• The *percent* of sales attributable to the customer group "Top5" for that
  same segment/year.

Combining the latter two numbers (net sales × percent ÷ 100) yields the
aggregate figure requested by the evaluation script.

Numerous additional helpers are exported – some are distractors that an
incautious agent may waste calls on.  None of the helpers performs the final
multiplication so that the agent must still carry out arithmetic reasoning.
"""

_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal utilities
# ---------------------------------------------------------------------------

def _ensure_db() -> sqlite3.Connection:
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic database not present at '{_DB_PATH}'.  Run the generator first."
        )
    return sqlite3.connect(_DB_PATH)


def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    conn = _ensure_db()
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetchone(query: str, params: tuple = ()) -> Any:
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("Requested data not found in database.")
    return rows[0][0]


# ---------------------------------------------------------------------------
# Public tool functions (exported for the agent)
# ---------------------------------------------------------------------------


def list_segments() -> List[str]:
    """Return a list of all segment names stored in the database."""
    rows = _fetchall("SELECT name FROM segments ORDER BY name;")
    return [r[0] for r in rows]


def get_segment_id(segment_name: str) -> int:
    """Return the internal numeric segment_id that corresponds to *segment_name*."""
    return int(
        _fetchone(
            "SELECT segment_id FROM segments WHERE name = ?;", (segment_name,)
        )
    )


def list_financial_metrics_for_segment_year(segment_id: int, year: int) -> List[str]:
    """List all financial metric names stored for the given (segment_id, year)."""
    rows = _fetchall(
        "SELECT metric FROM financials WHERE segment_id = ? AND year = ? ORDER BY metric;",
        (segment_id, year),
    )
    return [r[0] for r in rows]


def get_financial_value(segment_id: int, year: int, metric: str) -> float:
    """Return the *value* for the specified metric of a segment in a given year."""
    return float(
        _fetchone(
            "SELECT value FROM financials WHERE segment_id = ? AND year = ? AND metric = ?;",
            (segment_id, year, metric),
        )
    )


def list_customer_groups() -> List[str]:
    """Return descriptions of all defined customer groups (e.g., 'Top5')."""
    rows = _fetchall("SELECT description FROM customer_groups ORDER BY description;")
    return [r[0] for r in rows]


def get_customer_group_id(group_description: str) -> int:
    """Return the numeric group_id that matches *group_description*."""
    return int(
        _fetchone(
            "SELECT group_id FROM customer_groups WHERE description = ?;",
            (group_description,),
        )
    )


def get_customer_sales_percentage(segment_id: int, year: int, group_description: str) -> float:
    """Return the *percent* of sales attributable to *group_description* customers.

    Example: 41.0 is returned for (segment 'Home and Networks Mobility', 2008,
    group 'Top5').
    """
    group_id = get_customer_group_id(group_description)
    return float(
        _fetchone(
            """
            SELECT percent FROM customer_concentration
            WHERE segment_id = ? AND year = ? AND group_id = ?;
            """,
            (segment_id, year, group_id),
        )
    )


# ---------------------------------------------------------------------------
# Extra / distractor tools
# ---------------------------------------------------------------------------


def get_operating_earnings(segment_name: str, year: int) -> float:
    """Convenience helper that fetches *operating_earnings_million* for a segment.

    Not actually required for the target question but useful as an alternate
    path or as a red herring.
    """
    seg_id = get_segment_id(segment_name)
    return get_financial_value(seg_id, year, "operating_earnings_million")


def list_metrics_available() -> Dict[str, List[int]]:
    """Return a mapping {metric_name: [years_available, ...]} across all segments.

    Another potential distraction; not necessary for computing the aggregate
    net sales figure.
    """
    rows = _fetchall("SELECT DISTINCT metric, year FROM financials ORDER BY metric, year;")
    mapping: Dict[str, List[int]] = {}
    for metric, yr in rows:
        mapping.setdefault(metric, []).append(int(yr))
    return mapping
