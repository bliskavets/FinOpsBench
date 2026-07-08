import sqlite3
from typing import List, Optional, Union

"""
Augmented set of *tools* for the synthetic finance environment.
All functions operate on the database produced by
`synthetic_db_generator_augmented.py` and expose **only** high-level, safe
read-only access – no raw SQL allowed for the agent.

The schema recap (see generator for full details):

    asset_categories(id PK, name UNIQUE)
    risk_measures(id PK, measure UNIQUE)
    market_risk_values(id PK,
                       category_id  FK→asset_categories(id),
                       year,
                       risk_measure_id FK→risk_measures(id),
                       amount_millions)

The correct pathway to compute the 2018 Debt-to-Equity ratio is intentionally
multi-hop and can be achieved with the following sequence:

1. Discover available risk measures → pick the one called "10pct_decline".
2. Resolve that measure name to its primary-key *risk_measure_id*.
3. Discover available asset categories → identify "Debt" and "Equity".
4. Resolve those names to their *category_id*s.
5. Query `market_risk_values` for each (category_id, 2018, risk_measure_id)
   triplet to obtain the amounts.
6. Compute ratio = debt / equity (rounded to two decimals).

Several additional helper / distractor tools are provided to enlarge the search
space and make tool selection less obvious.
"""

###############################################################################
# Internal helpers – NOT exposed to the agent directly
###############################################################################

def _get_conn():
    """Return a read-only SQLite connection to the finance DB."""
    return sqlite3.connect("file:synthetic_finance.db?mode=ro", uri=True)

###############################################################################
# Lookup-level tools
###############################################################################

def list_risk_measures() -> List[str]:
    """Return all distinct risk-measure names sorted alphabetically."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT measure FROM risk_measures ORDER BY measure COLLATE NOCASE")
    measures = [row[0] for row in cur.fetchall()]
    conn.close()
    return measures


def get_risk_measure_id(measure_name: str) -> Optional[int]:
    """Map *measure_name* (e.g. "10pct_decline") → risk_measures.id.
    Returns None if the name does not exist.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM risk_measures WHERE measure = ?", (measure_name,))
    row = cur.fetchone()
    conn.close()
    return None if row is None else int(row[0])


def list_asset_categories() -> List[str]:
    """Return all asset-category names sorted alphabetically."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM asset_categories ORDER BY name COLLATE NOCASE")
    cats = [row[0] for row in cur.fetchall()]
    conn.close()
    return cats


def get_asset_category_id(category_name: str) -> Optional[int]:
    """Map *category_name* (e.g. "Debt") → asset_categories.id.
    Returns None if the name does not exist.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM asset_categories WHERE name = ?", (category_name,))
    row = cur.fetchone()
    conn.close()
    return None if row is None else int(row[0])


def list_years_with_data() -> List[int]:
    """Return every distinct calendar year for which any market-risk data exist."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT year FROM market_risk_values ORDER BY year")
    yrs = [row[0] for row in cur.fetchall()]
    conn.close()
    return yrs

###############################################################################
# Value-retrieval tools (core as well as a few distractors)
###############################################################################

def get_market_risk_amount_by_ids(
    *,
    category_id: int,
    year: int,
    risk_measure_id: int,
) -> Optional[float]:
    """Low-level access: fetch *amount_millions* for the exact DB IDs provided.

    The granularity forces an agent to first discover and resolve names to IDs
    before it can call this function successfully – creating an extra hop.
    Returns None if no matching row exists.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM market_risk_values
        WHERE category_id = ? AND year = ? AND risk_measure_id = ?
        """,
        (category_id, year, risk_measure_id),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


def get_total_risk_for_year_and_measure(year: int, measure_name: str) -> Optional[float]:
    """Convenience helper that returns the *Total* row for a given year/measure.
    Mostly a distractor – it is **not** sufficient to derive the debt-to-equity
    ratio, but an agent may (incorrectly) try to use it.
    """
    cat_id = get_asset_category_id("Total")
    meas_id = get_risk_measure_id(measure_name)
    if cat_id is None or meas_id is None:
        return None
    return get_market_risk_amount_by_ids(
        category_id=cat_id, year=year, risk_measure_id=meas_id
    )


def get_risk_time_series(category_name: str, measure_name: str) -> List[tuple]:
    """Return a list of (year, amount) pairs for a given category & measure.
    Useful for trend analysis but irrelevant to the final question, serving
    as another potential red herring.
    """
    cat_id = get_asset_category_id(category_name)
    meas_id = get_risk_measure_id(measure_name)
    if cat_id is None or meas_id is None:
        return []

    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT year, amount_millions
        FROM market_risk_values
        WHERE category_id = ? AND risk_measure_id = ?
        ORDER BY year
        """,
        (cat_id, meas_id),
    )
    rows = [(int(y), float(a)) for y, a in cur.fetchall()]
    conn.close()
    return rows

###############################################################################
# Mini-facts (static helpers) – pure distractors
###############################################################################

_FUN_FACTS = [
    "A 10% market decline is sometimes referred to as a market correction.",
    "Value-at-Risk (VaR) at 99% confidence is a common regulatory metric.",
    "The first modern stock exchange was established in Amsterdam in 1602.",
]


def get_random_finance_fact(seed: Optional[int] = None) -> str:
    """Return a random finance trivia fact (purely decorative)."""
    import random
    if seed is not None:
        random.seed(seed)
    return random.choice(_FUN_FACTS)
