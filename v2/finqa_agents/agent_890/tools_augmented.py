"""tools_augmented.py – High-level helper functions for the *augmented* synthetic
finance database.

All helpers deliberately expose only small, business-oriented slices of the
underlying data so that an agent must compose several calls to obtain the
information required to solve the task.  Direct SQL access is impossible: the
agent can only interact with the DB through the abstractions defined below.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional, Dict

_DB_PATH = "synthetic_finance.db"  # default file produced by the generator

# ---------------------------------------------------------------------------
# Low-level internal helpers (NOT exported) ----------------------------------
# ---------------------------------------------------------------------------

def _query_all(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Run *sql* and return *all* rows as a list of tuples."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall()


def _query_one(sql: str, params: Tuple = ()):  # -> single value/row
    """Run *sql* expecting exactly one row; raise if 0 rows returned."""
    rows = _query_all(sql, params)
    if not rows:
        raise ValueError("No data returned for query: " + sql)
    if len(rows) > 1:
        raise ValueError("Expected 1 row but got %d" % len(rows))
    return rows[0]


# ---------------------------------------------------------------------------
# Public tool functions ------------------------------------------------------
# ---------------------------------------------------------------------------
# The public API is intentionally granular.  Most numbers are reachable only
# after two calls (first discover a *handle* / *id*, then retrieve the value).
# ---------------------------------------------------------------------------

# --- Valuations table helpers ----------------------------------------------

def list_valuations_by_category(category: str) -> List[Tuple[int, str]]:
    """Return a list of (valuation_id, description) for *category*.
    Example categories: 'equity', 'debt', 'intangible'."""
    sql = """
        SELECT valuation_id, description
        FROM   valuations
        WHERE  asset_category = ?
        ORDER BY valuation_id;
    """
    return _query_all(sql, (category,))


def search_valuation_descriptions(keyword: str) -> List[Tuple[int, str]]:
    """Free-text search helper over the *description* column (case-insensitive).
    Returns (valuation_id, description) pairs whose description LIKE "%keyword%"."""
    sql = """
        SELECT valuation_id, description
        FROM   valuations
        WHERE  LOWER(description) LIKE '%' || LOWER(?) || '%'
        ORDER BY valuation_id;
    """
    return _query_all(sql, (keyword,))


def get_valuation_amount_millions(valuation_id: int) -> float:
    """Return the numeric amount expressed *in millions USD* for the given id.

    The "unit_scale" column can be either "million" or "thousand" in our data
    generator.  This helper normalises everything to millions so that callers
    don’t have to care.
    """
    sql = """
        SELECT amount, unit_scale
        FROM   valuations
        WHERE  valuation_id = ?;
    """
    amount, scale = _query_one(sql, (valuation_id,))
    amount = float(amount)
    scale = str(scale)
    if scale == "million":
        return amount
    elif scale == "thousand":
        return amount / 1_000.0
    else:
        raise ValueError(f"Unknown unit_scale '{scale}' for valuation_id={valuation_id}")


# --- Equity units helpers ---------------------------------------------------

def list_equity_unit_snapshots(share_class: str, status: Optional[str] = None) -> List[Tuple[int, int, str]]:
    """Return (registry_id, units_outstanding, effective_date) tuples filtered by
    *share_class* (e.g. 'Common').  If *status* is given (e.g. 'active'), the
    result is further filtered by that status."""
    if status is None:
        sql = """
            SELECT registry_id, units_outstanding, effective_date
            FROM   equity_units
            WHERE  share_class = ?
            ORDER BY effective_date DESC;
        """
        params = (share_class,)
    else:
        sql = """
            SELECT registry_id, units_outstanding, effective_date
            FROM   equity_units
            WHERE  share_class = ? AND status = ?
            ORDER BY effective_date DESC;
        """
        params = (share_class, status)
    return _query_all(sql, params)


def get_units_outstanding_by_registry(registry_id: int) -> int:
    """Return the integer *units_outstanding* for the specified registry id."""
    sql = """
        SELECT units_outstanding
        FROM   equity_units
        WHERE  registry_id = ?;
    """
    (units,) = _query_one(sql, (registry_id,))
    return int(units)


# --- Assets detail helpers --------------------------------------------------

def list_assets_by_segment(segment: str) -> List[Tuple[int, str]]:
    """Return list of (asset_id, description) for a given business *segment*.
    Example segments: 'Refining', 'Discontinued Operations'."""
    sql = """
        SELECT asset_id, description
        FROM   assets_detail
        WHERE  segment = ?
        ORDER BY asset_id;
    """
    return _query_all(sql, (segment,))


def search_asset_descriptions(keyword: str) -> List[Tuple[int, str]]:
    """Free-text search within *description* field of assets_detail (case-insensitive)."""
    sql = """
        SELECT asset_id, description
        FROM   assets_detail
        WHERE  LOWER(description) LIKE '%' || LOWER(?) || '%'
        ORDER BY asset_id;
    """
    return _query_all(sql, (keyword,))


def get_asset_book_value_millions(asset_id: int) -> float:
    """Return the *book_value_mm* (already in millions USD) for asset_id."""
    sql = """
        SELECT book_value_mm
        FROM   assets_detail
        WHERE  asset_id = ?;
    """
    (val,) = _query_one(sql, (asset_id,))
    return float(val)


# --- Miscellaneous noise helpers (intentionally irrelevant) -----------------

def get_quarterly_kpi_value(fiscal_quarter: str, kpi_name: str) -> float:
    """Return the numeric KPI value for the given quarter and KPI name.
    Example: get_quarterly_kpi_value('2009-Q2', 'EBITDA')"""
    sql = """
        SELECT kpi_value
        FROM   quarterly_kpis
        WHERE  fiscal_quarter = ? AND kpi_name = ?;
    """
    (val,) = _query_one(sql, (fiscal_quarter, kpi_name))
    return float(val)


# ---------------------------------------------------------------------------
# Convenience composite helper (single call) ---------------------------------
# ---------------------------------------------------------------------------

def compute_hep_common_unit_value() -> float:
    """A convenience wrapper that stitches all granular helpers together to derive
    the per-unit value for HEP *Common* units.  The logic mirrors the reference
    answer but is built exclusively on top of this module’s public API.

    Returned value is expressed in USD, rounded to 2 decimals.
    """
    # 1) Locate valuation id for the aggregate fair value of HEP common units
    cand = search_valuation_descriptions("HEP common units – aggregate fair value")
    if not cand:
        raise RuntimeError("Required valuation not found in DB.")
    valuation_id = cand[0][0]  # assume the first match

    fair_value_m = get_valuation_amount_millions(valuation_id)

    # 2) Locate asset id for properties & equipment related to Rio Grande
    asset_candidates = search_asset_descriptions("Rio Grande – properties & equipment")
    if not asset_candidates:
        raise RuntimeError("Required asset not found in DB.")
    asset_id = asset_candidates[0][0]

    props_equipment_m = get_asset_book_value_millions(asset_id)

    # 3) Find registry snapshot for active Common units as of 2009-12-01
    snapshots = list_equity_unit_snapshots("Common", status="active")
    if not snapshots:
        raise RuntimeError("No active Common unit snapshot found.")
    registry_id = snapshots[0][0]  # the most recent comes first (ORDER BY date DESC)

    total_units = get_units_outstanding_by_registry(registry_id)

    per_unit_value = round((fair_value_m - props_equipment_m) * 1_000_000 / total_units, 2)
    return per_unit_value


__all__ = [
    # Valuation helpers
    "list_valuations_by_category",
    "search_valuation_descriptions",
    "get_valuation_amount_millions",
    # Equity helpers
    "list_equity_unit_snapshots",
    "get_units_outstanding_by_registry",
    # Asset helpers
    "list_assets_by_segment",
    "search_asset_descriptions",
    "get_asset_book_value_millions",
    # Noise (irrelevant) helper
    "get_quarterly_kpi_value",
    # Composite convenience function (could be used by reference plan)
    "compute_hep_common_unit_value",
]
