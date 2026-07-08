import sqlite3
import os
from functools import lru_cache

"""
A richer set of TOOLS built on top of the augmented database produced by
`synthetic_db_generator_augmented.py`.

Design principles:
1. Expose *granular* accessors (gross-margin & margin-percent) that are
   REQUIRED to ultimately derive the sought revenue (North-America 2001).
2. Expose a SMALL number of higher-level helpers & decoys that may tempt an
   agent to take shortcuts or wander into irrelevant territory, increasing
   the difficulty of the environment.
3. Do **NOT** expose direct SQL access.  All interaction must go through the
   curated API below.
"""

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools) ------------------------------------
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

@lru_cache(maxsize=1)
def _get_conn():
    """Return a cached connection to the SQLite DB."""
    return sqlite3.connect(DB_PATH)

@lru_cache(maxsize=None)
def _get_region_id(region_name: str) -> int:
    cur = _get_conn().cursor()
    cur.execute("SELECT id FROM regions WHERE lower(name)=lower(?)", (region_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown region '{region_name}'.")
    return row[0]

@lru_cache(maxsize=None)
def _get_metric_id(metric_name: str) -> int:
    cur = _get_conn().cursor()
    cur.execute("SELECT id FROM metrics WHERE name=?", (metric_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown metric '{metric_name}'.")
    return row[0]

# ---------------------------------------------------------------------------
# Public TOOLS ---------------------------------------------------------------
# ---------------------------------------------------------------------------

def list_available_regions() -> list:
    """Return the list of all regions present in the DB."""
    cur = _get_conn().cursor()
    cur.execute("SELECT name FROM regions ORDER BY name;")
    return [r[0] for r in cur.fetchall()]


def list_available_metrics() -> list:
    """Return the list of metric names that can be queried for at least one region."""
    cur = _get_conn().cursor()
    cur.execute("SELECT name FROM metrics ORDER BY name;")
    return [m[0] for m in cur.fetchall()]


def get_region_financial_metric(region: str, year: int, metric_name: str) -> float:
    """
    Generic accessor – retrieve the numeric *value* stored for a specific
    (region, metric, year) triple.

    This tool is versatile but may raise an error when a metric is not stored
    for the given combination (e.g. revenue for North-America 2001 is
    purposely absent, nudging the agent towards using lower-level metrics).
    """
    region_id = _get_region_id(region)
    metric_id = _get_metric_id(metric_name)

    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT value
          FROM region_financials
         WHERE region_id=? AND metric_id=? AND year=?
        """,
        (region_id, metric_id, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No data for region='{region}', metric='{metric_name}', year={year}."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# Convenience wrappers (make agent reasoning multi-hop but a bit structured)
# ---------------------------------------------------------------------------

def get_region_gross_margin_million(region: str, year: int) -> float:
    """Return gross-margin in millions for the given region & year."""
    return get_region_financial_metric(region, year, "gross_margin_million")


def get_region_margin_percent(region: str, year: int) -> float:
    """Return gross-margin percentage (of revenue) for the given region & year."""
    return get_region_financial_metric(region, year, "margin_percent")


# ---------------------------------------------------------------------------
# Higher-level helper that still requires inputs (optional usage) ------------
# ---------------------------------------------------------------------------

def compute_revenue_from_margin(gross_margin_million: float, margin_percent: float) -> float:
    """Compute revenue (in millions) given a gross-margin value and its % share."""
    if margin_percent == 0:
        raise ZeroDivisionError("Margin percent cannot be zero.")
    return gross_margin_million / (margin_percent / 100.0)


# ---------------------------------------------------------------------------
# Decoy / distraction tools (do NOT help with the final answer) -------------
# ---------------------------------------------------------------------------

def get_region_revenue_million_if_available(region: str, year: int) -> float:
    """
    Retrieve revenue directly *if* stored for that region & year.  For
    North-America 2001 this will raise – other combinations succeed and may
    lure an inattentive agent into thinking the metric is always present.
    """
    return get_region_financial_metric(region, year, "revenue_million")


def get_random_news_headline(region: str) -> str:
    """Return the most recent news headline stored for the region (irrelevant)."""
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT headline FROM news_headlines WHERE lower(region)=lower(?) ORDER BY published DESC LIMIT 1;",
        (region,),
    )
    row = cur.fetchone()
    return row[0] if row else "No headline available."
