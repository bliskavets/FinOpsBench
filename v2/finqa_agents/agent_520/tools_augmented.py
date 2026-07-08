import sqlite3
from typing import List, Tuple, Optional

""" 
Toolbox for the AUGMENTED synthetic finance database.
All direct SQL access is encapsulated here so that an LLM agent must
reason which high-level helper to call – it never touches raw queries.
"""

DB_PATH = "synthetic_finance.db"

# -------------------------------------------------------------------------
# Low-level internal helper
# -------------------------------------------------------------------------

def _fetch_single_value(query: str, params: Tuple) -> Optional[float]:
    """Run a SELECT that should return exactly one cell (1 row × 1 col)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_all_rows(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# -------------------------------------------------------------------------
# Publicly exposed TOOLS (meant for agent consumption)                     #
# -------------------------------------------------------------------------

def get_report_id_by_date(report_date: str) -> int:
    """Return internal report_id for a given ISO date (e.g. "2015-12-26")."""
    rid = _fetch_single_value("SELECT report_id FROM reports WHERE report_date = ?;", (report_date,))
    if rid is None:
        raise ValueError(f"No report found for date {report_date}.")
    return int(rid)


def get_category_id_by_name(category_name: str) -> int:
    """Return internal category_id for the textual category label (e.g. "vested")."""
    cid = _fetch_single_value("SELECT category_id FROM categories WHERE name = ?;", (category_name,))
    if cid is None:
        raise ValueError(f"No category named '{category_name}'.")
    return int(cid)


def get_num_options_millions(report_id: int, category_id: int) -> float:
    """Return the number of options (in millions) for the (report_id, category_id) pair."""
    val = _fetch_single_value(
        """
        SELECT num_options_millions
        FROM option_metrics
        WHERE report_id = ? AND category_id = ?;
        """,
        (report_id, category_id),
    )
    if val is None:
        raise ValueError("Combination of report_id and category_id not found in option_metrics.")
    return float(val)


# Convenience wrapper (single hop) – still useful but not enough on its own
# -------------------------------------------------------------------------

def get_num_options_millions_by_labels(report_date: str, category_name: str) -> float:
    """Fetch num_options_millions using human-readable labels (wrapper around 2 calls above)."""
    r_id = get_report_id_by_date(report_date)
    c_id = get_category_id_by_name(category_name)
    return get_num_options_millions(r_id, c_id)


# Aggregation helper (distractor but potentially handy) -------------------

def sum_num_options_across_categories(report_date: str, category_names: List[str]) -> float:
    """Return the combined num_options_millions for multiple categories on a report date."""
    total = 0.0
    for cat in category_names:
        total += get_num_options_millions_by_labels(report_date, cat)
    return total


# Extra (noise) tools – may look useful but aren't needed for the answer --

def get_weighted_avg_exercise_price(report_date: str, category_name: str) -> float:
    """Return weighted-avg exercise price for a category/date (mostly distractor)."""
    return _get_metric_value(report_date, category_name, "weighted_avg_exercise_price")


def get_aggregate_intrinsic_value(report_date: str, category_name: str) -> float:
    """Return aggregate intrinsic value (in millions) for a category/date (distractor)."""
    return _get_metric_value(report_date, category_name, "aggregate_intrinsic_millions")


def _get_metric_value(report_date: str, category_name: str, column: str) -> float:
    r_id = get_report_id_by_date(report_date)
    c_id = get_category_id_by_name(category_name)
    val = _fetch_single_value(
        f"SELECT {column} FROM option_metrics WHERE report_id = ? AND category_id = ?;",
        (r_id, c_id),
    )
    if val is None:
        raise ValueError("Metric value not found.")
    return float(val)

# Percentage calculation tool --------------------------------------------

def calculate_percentage(numerator: float, denominator: float, rounding: int = 0) -> str:
    """Return (numerator / denominator) as a percentage string rounded per `rounding`."""
    if denominator == 0:
        raise ValueError("Denominator cannot be zero in percentage calculation.")
    pct = (numerator / denominator) * 100
    if rounding == 0:
        pct_str = f"{round(pct)}%"
    else:
        pct_str = f"{round(pct, rounding):.{rounding}f}%"
    return pct_str
