import sqlite3
from typing import List, Optional

"""Augmented tool set that exposes high-level, human-readable helpers on top of
an underlying SQLite database (synthetic_finance.db).

The target information is deliberately spread across several tables.  The tools
below represent *abstractions* that an agent can call – they never allow raw
SQL queries.  Some tools are essential for the task, while others are merely
plausible distractions.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetchone(query: str, params: tuple = ()) -> Optional[tuple]:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# Exposed tools (These functions will be registered with the agent)
# ---------------------------------------------------------------------------

def list_cross_border_components(year: int) -> List[str]:
    """Return all component names that make up cross-border outstandings for a year.

    Example: list_cross_border_components(2008) → ["deposits_with_banks", ...]
    """
    rows = _fetchall(
        "SELECT component FROM cross_border_components WHERE year = ? ORDER BY component;",
        (year,),
    )
    return [r[0] for r in rows]


def get_component_amount(year: int, component: str) -> float:
    """Return the cross-border amount (in millions) for the specified component & year.

    Raises ValueError if the pair (year, component) does not exist.
    """
    row = _fetchone(
        "SELECT amount_million FROM cross_border_components WHERE year = ? AND component = ?;",
        (year, component),
    )
    if row is None:
        raise ValueError(f"No data found for component '{component}' in year {year}")
    return float(row[0])


def get_metric_value(year: int, metric: str) -> float:
    """Return a numeric value for a given metric & year.

    Metrics include, for instance, "cross_border_to_total_assets_pct",
    "tier1_capital_ratio", etc.
    """
    row = _fetchone(
        "SELECT value FROM metrics WHERE year = ? AND metric = ?;",
        (year, metric),
    )
    if row is None:
        raise ValueError(f"Metric '{metric}' not found for year {year}")
    return float(row[0])

# -------------------------  Distraction / supplemental tools  --------------

def get_domestic_assets(year: int) -> float:
    """Return total domestic assets for the provided year (millions).  Irrelevant for the task but might look tempting."""
    row = _fetchone(
        "SELECT amount_million FROM domestic_assets WHERE year = ?;",
        (year,),
    )
    if row is None:
        raise ValueError(f"Domestic assets not found for year {year}")
    return float(row[0])


def get_credit_rating(agency: str, year: int) -> str:
    """Return the credit rating assigned by a rating agency for the given year."""
    row = _fetchone(
        "SELECT rating FROM credit_ratings WHERE agency = ? AND year = ?;",
        (agency, year),
    )
    if row is None:
        raise ValueError(f"Rating from {agency} for year {year} not found")
    return str(row[0])


def get_tier1_capital_ratio(year: int) -> float:
    """Convenience wrapper that fetches the Tier-1 capital ratio (in %) for a year."""
    return get_metric_value(year, "tier1_capital_ratio")