import sqlite3
from datetime import date
from typing import List, Dict, Tuple

"""
A richer toolset that works on the **augmented** synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.

NOTE:
-----
The ground-truth numbers that allow one to answer the target
question (the total amount for the *"long-term debt"* category and the
grand *"total"* of all contractual obligations) are intentionally NOT
retrievable through a single direct call.  An agent has to:
1. Resolve a category name to its surrogate key (id).
2. Use that id to retrieve the total amount stored in
   `obligations_summary`.
3. Repeat for the grand total.
4. Compute the percentage relationship of the two figures.

Along the way, additional tools expose alternative / irrelevant data
(e.g. market-risk metrics) so that careless agents might get sidetracked.
"""

DB_PATH = "synthetic_finance.db"

# ------------------------------------------------------------------
# Low-level helpers (internal use only)
# ------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple = ()):
    """Execute *query* and return the first column of the first row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no rows – check inputs.")
    return row[0]


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ------------------------------------------------------------------
# Core contractual-obligations tools (relevant to the question)
# ------------------------------------------------------------------

def get_category_id(category_name: str) -> int:
    """
    Given a contractual-obligation *category_name* (e.g. "long-term debt"),
    return its internal numeric identifier as stored in
    `obligation_categories.id`.
    """
    query = "SELECT id FROM obligation_categories WHERE name = ?"
    return int(_fetch_one(query, (category_name,)))


def get_total_amount_for_category_id(category_id: int) -> float:
    """
    Given an obligation *category_id*, return the *total_amount* (in
    millions of dollars) from `obligations_summary`.
    """
    query = "SELECT total_amount FROM obligations_summary WHERE category_id = ?"
    return float(_fetch_one(query, (category_id,)))


def get_total_amount(category_name: str) -> float:
    """
    Convenience wrapper that combines `get_category_id` and
    `get_total_amount_for_category_id` so callers can obtain the total
    amount directly from a *category_name* in **two** calls instead of
    one.  Provided mainly for comparison; using it yields a shorter path
    than the fully decomposed route but still requires two numerical
    figures for the final ratio.
    """
    cid = get_category_id(category_name)
    return get_total_amount_for_category_id(cid)


def list_term_buckets_for_category(category_name: str) -> Dict[str, float]:
    """
    Return a mapping of *term_bucket* -> *amount* (in millions) for the
    given *category_name* obtained from `obligations_by_term`.
    Useful if an agent wants to verify that the bucketed data do in fact
    sum to the category total.
    """
    cid = get_category_id(category_name)
    rows = _fetch_all(
        "SELECT term_bucket, amount FROM obligations_by_term WHERE category_id = ?",
        (cid,),
    )
    return {bucket: float(amt) for bucket, amt in rows}


def compute_percentage_part_of_total(part: float, total: float) -> str:
    """
    Compute what percentage *part* represents of *total* and return a
    string formatted with one decimal place and the percent sign, e.g.
    "71.9%".
    """
    if total == 0:
        raise ValueError("Total cannot be zero when calculating a percentage.")
    pct = (part / total) * 100
    return f"{pct:.1f}%"

# ------------------------------------------------------------------
# Supplementary / potentially distracting tools
# ------------------------------------------------------------------

def list_all_obligation_categories() -> List[str]:
    """Return the names of every obligation category in the database."""
    rows = _fetch_all("SELECT name FROM obligation_categories ORDER BY name")
    return [r[0] for r in rows]


def get_market_risk_metrics_for_date(target_date: str) -> List[Tuple[str, float]]:
    """
    Retrieve all *market_risk_metrics* (metric_name, metric_value) for a
    given ISO-formatted *target_date* (YYYY-MM-DD).
    This data is **not** necessary for answering the contractual-
    obligations question but is included to broaden the action space.
    """
    rows = _fetch_all(
        "SELECT metric_name, metric_value FROM market_risk_metrics WHERE metric_date = ?",
        (target_date,),
    )
    return [(name, float(val)) for name, val in rows]


def get_today_market_risk_snapshot() -> List[Tuple[str, float]]:
    """
    Convenience helper that returns the most recent market risk metrics
    (i.e. for today's date according to the system clock).
    """
    today = date.today().isoformat()
    return get_market_risk_metrics_for_date(today)
