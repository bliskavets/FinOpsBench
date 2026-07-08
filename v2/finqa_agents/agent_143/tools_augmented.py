"""
tools_augmented.py
===================
High-level helper utilities ("tools") that expose carefully curated views of
`synthetic_finance.db` produced by *synthetic_db_generator_augmented.py*.

The goal of this module is two-fold:
1. Provide everything an agent *needs* to eventually answer the question.
2. Provide *extra* utilities that look appealing but are either unnecessary or
   only provide partial information, therefore increasing the reasoning depth
   required from an agent.

Rules enforced by this file:
• The agent never receives raw SQL access – only these abstractions.
• All functions raise ValueError with a human-readable message when the
  requested information is not available so that the agent can recover.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

_DB_PATH = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a read-only connection to the SQLite database (URI mode)."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic_finance.db database file was not found. Make sure "
            "`synthetic_db_generator_augmented.py` has been executed first."
        )
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Area / geography-related tools
# ---------------------------------------------------------------------------

def list_all_areas() -> List[str]:
    """Return the list of *all* geographic area names contained in the DB."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM areas ORDER BY name ASC;")
        rows = [r[0] for r in cur.fetchall()]
    if not rows:
        raise ValueError("No areas found in the database.")
    return rows


def list_areas_by_region(region: str) -> List[str]:
    """Return area names that belong to the given high-level region code (US, CA, INTL…)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM areas WHERE lower(region)=lower(?) ORDER BY name ASC;", (region,))
        rows = [r[0] for r in cur.fetchall()]
    if not rows:
        raise ValueError(f"No areas found for region '{region}'.")
    return rows


# ---------------------------------------------------------------------------
# Product-related helpers
# ---------------------------------------------------------------------------

def list_available_products() -> List[str]:
    """Return all product codes present in the DB (e.g. oil, gas, ngl)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT product_code FROM products ORDER BY product_code ASC;")
        rows = [r[0] for r in cur.fetchall()]
    if not rows:
        raise ValueError("No products found in the database.")
    return rows


def get_product_description(product_code: str) -> str:
    """Return the human description of the given product code."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT description FROM products WHERE lower(product_code)=lower(?);", (product_code,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Product '{product_code}' not found.")
    return row[0]


# ---------------------------------------------------------------------------
# Production forecast tools (multi-hop access encouraged)
# ---------------------------------------------------------------------------

def find_areas_with_product_for_year(product_code: str, year: int) -> List[str]:
    """Return all area *names* that have a production forecast entry for the given product & year."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT a.name
            FROM production_forecast pf
            JOIN areas a ON a.area_id = pf.area_id
            WHERE lower(pf.product_code)=lower(?) AND pf.year=?
            ORDER BY a.name ASC;
            """,
            (product_code, year),
        )
        rows = [r[0] for r in cur.fetchall()]
    if not rows:
        raise ValueError(
            f"No production forecast found for product '{product_code}' in year {year}."
        )
    return rows


def get_forecast_volume(area_name: str, product_code: str, year: int) -> float:
    """Return the forecast *volume* for the specified area/product/year.

    The unit depends on the product (mmbbl for oil in our data set).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT pf.volume
            FROM production_forecast pf
            JOIN areas a ON a.area_id = pf.area_id
            WHERE lower(a.name)=lower(?) AND lower(pf.product_code)=lower(?) AND pf.year=?;
            """,
            (area_name, product_code, year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No forecast volume found for area '{area_name}', product '{product_code}', year {year}."
        )
    return float(row[0])


def get_total_volume_for_product_year(product_code: str, year: int) -> float:
    """Convenience helper that aggregates all areas (single-hop shortcut).

    This function *could* yield the total oil volume directly, making the
    solution shorter, but it is *not* required for the correct plan – that plan
    purposefully uses the more granular functions to increase hop count.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(volume)
            FROM production_forecast
            WHERE lower(product_code)=lower(?) AND year=?;
            """,
            (product_code, year),
        )
        total = cur.fetchone()[0]
    if total is None:
        raise ValueError(
            f"No aggregate volume found for product '{product_code}' in year {year}."
        )
    return float(total)


# ---------------------------------------------------------------------------
# Reserve snapshot / percentage helpers
# ---------------------------------------------------------------------------

def get_snapshot_id(as_of_date: str) -> int:
    """Return the snapshot_id corresponding to the provided ISO date string."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT snapshot_id FROM reserve_snapshots WHERE as_of_date=?;", (as_of_date,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No reserve snapshot found for date '{as_of_date}'.")
    return int(row[0])


def get_reserve_percentage(snapshot_id: int, reserve_type: str) -> float:
    """Return the percentage for a given reserve classification *within* a snapshot."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT percentage
            FROM reserve_percentages
            WHERE snapshot_id=? AND lower(reserve_type)=lower(?);
            """,
            (snapshot_id, reserve_type),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No percentage found for reserve_type '{reserve_type}' in snapshot {snapshot_id}."
        )
    return float(row[0])


def get_reserve_percentage_direct(reserve_type: str, *, as_of_date: str) -> float:
    """One-liner helper: combine snapshot lookup + percentage fetch.

    This helper is NOT used in the multi-hop reference plan but may tempt a
    less careful agent into shorter reasoning chains – increasing the threat of
    brittle solutions.
    """
    sid = get_snapshot_id(as_of_date)
    return get_reserve_percentage(sid, reserve_type)


# ---------------------------------------------------------------------------
# Miscellaneous decoy helpers (noise)
# ---------------------------------------------------------------------------

# These utilities look plausible but are irrelevant / misleading with respect
# to the final question. They are added to enlarge the toolset and therefore
# the action space that an agent must search.

def list_high_production_areas(threshold: float, product_code: str, year: int) -> List[str]:
    """Return area names whose forecast volume exceeds *threshold* for a given product/year."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT a.name
            FROM production_forecast pf
            JOIN areas a ON a.area_id = pf.area_id
            WHERE lower(pf.product_code)=lower(?) AND pf.year=? AND pf.volume > ?
            ORDER BY pf.volume DESC;
            """,
            (product_code, year, threshold),
        )
        rows = [r[0] for r in cur.fetchall()]
    return rows


def get_region_total(region: str, product_code: str, year: int) -> float:
    """Return total forecast volume for all areas in a given region (decoy)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(pf.volume)
            FROM production_forecast pf
            JOIN areas a ON a.area_id = pf.area_id
            WHERE lower(a.region)=lower(?) AND lower(pf.product_code)=lower(?) AND pf.year=?;
            """,
            (region, product_code, year),
        )
        total = cur.fetchone()[0]
    if total is None:
        raise ValueError(
            f"No production found for region '{region}', product '{product_code}', year {year}."
        )
    return float(total)
