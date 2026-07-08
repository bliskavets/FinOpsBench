"""tools_augmented.py – Public toolset for the *augmented* synthetic finance DB
-----------------------------------------------------------------------
Only the functions declared in the __all__ list are considered public
API surface for the agent.  All other helpers are internal.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Internal DB helpers (never exposed to the agent)
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_ro_conn() -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* SQLite connection."""
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetchone(query: str, params: Tuple = ()):
    with _get_ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


def _fetchall(query: str, params: Tuple = ()):
    with _get_ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# =============================================================================
#                               PUBLIC TOOLS
# =============================================================================
__all__ = [
    "list_segment_aliases",
    "resolve_segment_alias",
    "list_balance_types",
    "get_balance_value",
    "convert_unit",
    "calculate_percentage_change",
    "format_as_percentage",
    "get_available_years_for_segment",
]


# ---------------------------------------------------------------------------
# 1)   SEGMENT-RELATED TOOLS
# ---------------------------------------------------------------------------

def list_segment_aliases() -> Dict[str, str]:
    """Return a mapping of every alias -> canonical segment name.

    Example:
        {"Integrated Agency": "IAN", "IAN": "IAN", "CMG": "CMG"}
    """
    rows = _fetchall(
        """
        SELECT segment_aliases.alias, segments.name
        FROM   segment_aliases
        JOIN   segments ON segment_aliases.segment_id = segments.id
        """
    )
    return {alias: name for alias, name in rows}


def resolve_segment_alias(alias: str) -> str:
    """Resolve any segment *alias* to the canonical segment *name*.

    Raises
    ------
    ValueError
        If the alias cannot be resolved.
    """
    row = _fetchone(
        """
        SELECT segments.name
        FROM   segment_aliases
        JOIN   segments ON segment_aliases.segment_id = segments.id
        WHERE  LOWER(segment_aliases.alias) = LOWER(?)
        """,
        (alias.strip(),),
    )
    if row is None:
        raise ValueError(f"Unknown segment alias: {alias}")
    return row[0]


# ---------------------------------------------------------------------------
# 2)   BALANCE-RELATED TOOLS
# ---------------------------------------------------------------------------

def list_balance_types() -> List[str]:
    """Return the list of balance types available (e.g., ['goodwill', 'cash'])."""
    rows = _fetchall("SELECT name FROM balance_types ORDER BY name")
    return [r[0] for r in rows]


def get_balance_value(segment_identifier: str, year: int, balance_type: str) -> Tuple[float, str]:
    """Retrieve a balance amount + unit for the given segment / year / type.

    Parameters
    ----------
    segment_identifier : str
        Can be either a canonical segment name *or* any registered alias.
    year : int
        Fiscal year (e.g. 2009).
    balance_type : str
        Name of the balance type (e.g. 'goodwill').

    Returns
    -------
    Tuple[float, str]
        A tuple ``(amount, unit)`` where *unit* might be 'millions', 'thousands', etc.
    """
    # 1) Resolve alias → canonical segment name
    segment_name = (
        segment_identifier.upper()
        if _fetchone("SELECT 1 FROM segments WHERE name = ?", (segment_identifier.upper(),))
        else resolve_segment_alias(segment_identifier)
    )

    # 2) Resolve IDs
    seg_row = _fetchone("SELECT id FROM segments WHERE name = ?", (segment_name,))
    if seg_row is None:
        raise ValueError(f"Unknown segment: {segment_name}")
    seg_id = seg_row[0]

    bt_row = _fetchone("SELECT id FROM balance_types WHERE name = ?", (balance_type.lower(),))
    if bt_row is None:
        raise ValueError(f"Unknown balance type: {balance_type}")
    bt_id = bt_row[0]

    # 3) Lookup balance value
    bal_row = _fetchone(
        """
        SELECT amount, unit
        FROM   balances
        WHERE  segment_id = ? AND year = ? AND balance_type_id = ?
        """,
        (seg_id, year, bt_id),
    )
    if bal_row is None:
        raise ValueError(
            f"No {balance_type} balance for segment {segment_name} in year {year}"
        )
    amount, unit = bal_row
    return float(amount), unit


# ---------------------------------------------------------------------------
# 3)   UNIT CONVERSION (simple helper)
# ---------------------------------------------------------------------------

_UNIT_FACTOR: Dict[Tuple[str, str], float] = {
    ("thousands", "millions"): 0.001,
    ("millions", "millions"): 1.0,
    ("thousands", "thousands"): 1.0,
    ("millions", "thousands"): 1000.0,
}


def convert_unit(amount: float, from_unit: str, to_unit: str = "millions") -> float:
    """Convert *amount* from ``from_unit`` to ``to_unit``.

    Supported units: 'thousands', 'millions'. Raises if unsupported.
    """
    key = (from_unit.lower(), to_unit.lower())
    if key not in _UNIT_FACTOR:
        raise ValueError(f"Unsupported unit conversion: {from_unit} → {to_unit}")
    return amount * _UNIT_FACTOR[key]


# ---------------------------------------------------------------------------
# 4)   GENERIC MATH HELPERS
# ---------------------------------------------------------------------------

def calculate_percentage_change(original_value: float, new_value: float) -> float:
    """Return percentage *decrease* from original → new.

    Positive = decrease, Negative = increase.
    """
    if original_value == 0:
        raise ZeroDivisionError("Cannot calculate percentage change from 0 base value.")
    return (original_value - new_value) / original_value * 100


def format_as_percentage(value: float, decimals: int = 2) -> str:
    """Format number as percentage string (e.g., 1.47%)."""
    return f"{value:.{decimals}f}%"


# ---------------------------------------------------------------------------
# 5)   DISCOVERY TOOL (optional but handy)
# ---------------------------------------------------------------------------

def get_available_years_for_segment(segment_identifier: str, balance_type: str = "goodwill") -> List[int]:
    """Return sorted list of years for which *balance_type* data exists."""
    segment_name = (
        segment_identifier.upper()
        if _fetchone("SELECT 1 FROM segments WHERE name = ?", (segment_identifier.upper(),))
        else resolve_segment_alias(segment_identifier)
    )
    seg_id = _fetchone("SELECT id FROM segments WHERE name = ?", (segment_name,))[0]
    bt_id = _fetchone("SELECT id FROM balance_types WHERE name = ?", (balance_type.lower(),))[0]
    rows = _fetchall(
        "SELECT DISTINCT year FROM balances WHERE segment_id = ? AND balance_type_id = ? ORDER BY year",
        (seg_id, bt_id),
    )
    return [r[0] for r in rows]
