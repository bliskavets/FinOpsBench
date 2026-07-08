import argparse
import sqlite3
from functools import lru_cache
from typing import List

"""
tools_augmented.py
------------------
A richer tool-set that sits on top of the augmented database produced by
`synthetic_db_generator_augmented.py`.  The goal is to provide enough
abstractions for an LLM-based agent to answer the question *indirectly* while
adding additional – and potentially distracting – capabilities.

All public callables are automatically exposed to the agent via the `TOOLS`
list at the bottom of the file.
"""

DB_PATH = "synthetic_finance.db"

# ──────────────────────────────────────────────────────────────────────────────
# Low-level helpers (NOT exposed to the agent)                                 
# ──────────────────────────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def _get_conn() -> sqlite3.Connection:
    """Return a cached SQLite connection to avoid reconnect overhead."""
    return sqlite3.connect(DB_PATH)


def _fetchone(query: str, params=()):
    cur = _get_conn().cursor()
    cur.execute(query, params)
    return cur.fetchone()


# ──────────────────────────────────────────────────────────────────────────────
# Public tools                                                                  
# ──────────────────────────────────────────────────────────────────────────────

# 1. Discovery helpers – mostly noise but sometimes handy

def list_geographies() -> List[str]:
    """Return all geography names known to the system (including aggregate)."""
    cur = _get_conn().cursor()
    cur.execute("SELECT name FROM geography ORDER BY name;")
    return [row[0] for row in cur.fetchall()]


def list_years_available() -> List[int]:
    """Return distinct fiscal years for which door data exists."""
    cur = _get_conn().cursor()
    cur.execute("SELECT DISTINCT year FROM door_stats ORDER BY year;")
    return [row[0] for row in cur.fetchall()]


# 2. Core helpers that are actually needed to solve the task

def get_geography_id(name: str) -> int:
    """Translate a geography *name* to its primary-key ID.

    Example:  get_geography_id("europe") -> 2  (the concrete value can vary)
    """
    row = _fetchone("SELECT id FROM geography WHERE LOWER(name)=LOWER(?);", (name,))
    if row is None:
        raise ValueError(f"Unknown geography: {name}")
    return row[0]


def get_channels_for_geography_year(geo_id: int, year: int) -> List[str]:
    """Return all channels that have door rows for the given geo/year."""
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT DISTINCT c.name
          FROM door_stats ds
          JOIN channel c ON c.id = ds.channel_id
         WHERE ds.geography_id=? AND ds.year=?
         ORDER BY c.name;
        """,
        (geo_id, year),
    )
    return [row[0] for row in cur.fetchall()]


def get_doors_by_geography_channel_year(geo_id: int, channel: str, year: int) -> int:
    """Return door count for a specific geo / channel / year combination."""
    row = _fetchone(
        """
        SELECT doors
          FROM door_stats ds
          JOIN channel c ON c.id = ds.channel_id
         WHERE ds.geography_id=? AND LOWER(c.name)=LOWER(?) AND ds.year=?;
        """,
        (geo_id, channel, year),
    )
    if row is None:
        raise ValueError(
            f"No door record for geo_id={geo_id}, channel='{channel}', year={year}"
        )
    return row[0]


def get_aggregate_doors_for_geography_year(name: str, year: int) -> int:
    """Return the aggregate door count for *geography* in the given *year*.

    The function first looks for a pre-aggregated row where channel='aggregate'.
    If none exists, it falls back to summing individual channels.
    """

    geo_id = get_geography_id(name)

    # Try the fast path (channel = 'aggregate')
    row = _fetchone(
        """
        SELECT doors
          FROM door_stats ds
          JOIN channel c ON c.id = ds.channel_id
         WHERE ds.geography_id=? AND LOWER(c.name)='aggregate' AND ds.year=?;
        """,
        (geo_id, year),
    )
    if row is not None:
        return row[0]

    # Fallback – sum all channels for that geo/year
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT SUM(doors)
          FROM door_stats
         WHERE geography_id=? AND year=?;
        """,
        (geo_id, year),
    )
    agg = cur.fetchone()[0]
    if agg is None:
        raise ValueError(f"No door data for geography '{name}' and year {year}.")
    return agg


def get_total_doors_for_year(year: int) -> int:
    """Return the (pre-calculated) total number of doors across all geographies."""
    return get_aggregate_doors_for_geography_year("total", year)


# 3. Generic math helper (re-export from simple environment for convenience)

def calculate_percentage(part: int, whole: int) -> int:
    """Return `part` as a rounded whole-number percentage of `whole`."""
    if whole == 0:
        raise ZeroDivisionError("'whole' must be non-zero")
    return round(part / whole * 100)


# 4. Distractor helper – completely irrelevant to the final answer

def get_revenue_usd(geography_name: str, year: int) -> float:
    """Return fabricated revenue figures (noise – not needed to solve the task)."""
    geo_id = get_geography_id(geography_name)
    row = _fetchone(
        "SELECT revenue_usd FROM sales_figures WHERE geography_id=? AND fiscal_year=?;",
        (geo_id, year),
    )
    if row is None:
        raise ValueError("No revenue data for the given parameters")
    return row[0]


# ──────────────────────────────────────────────────────────────────────────────
# Tool registry (exposed to the agent)                                         
# ──────────────────────────────────────────────────────────────────────────────

TOOLS = [
    # discovery / info
    list_geographies,
    list_years_available,
    # core ones
    get_geography_id,
    get_channels_for_geography_year,
    get_doors_by_geography_channel_year,
    get_aggregate_doors_for_geography_year,
    get_total_doors_for_year,
    calculate_percentage,
    # decoy
    get_revenue_usd,
]

# ──────────────────────────────────────────────────────────────────────────────
# Optional CLI for quick manual tests                                          
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Quick test for the augmented tools module.")
    parser.add_argument("geography", nargs="?", default="europe", help="Geography name (e.g., 'europe')")
    parser.add_argument("year", nargs="?", type=int, default=2011, help="Fiscal year")
    args = parser.parse_args()

    part = get_aggregate_doors_for_geography_year(args.geography, args.year)
    total = get_total_doors_for_year(args.year)
    pct = calculate_percentage(part, total)
    print(f"{args.geography} represents {pct}% of total doors in {args.year} ( {part} / {total} ).")