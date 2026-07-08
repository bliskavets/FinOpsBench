"""Augmented toolset that sits on top of the *augmented* synthetic_finance.db
created by synthetic_db_generator_augmented.py.

Each tool is intentionally fairly small-grained so that an agent has to chain
several of them together in order to obtain the final answer.  In addition, a
few irrelevant (distractor) tools are provided so that the action space is not
trivial.

All monetary figures are stored in *millions of U.S. dollars*.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple, Union

# ---------------------------------------------------------------------------
# Internal helpers (not intended to be called directly by the language model)
# ---------------------------------------------------------------------------

DB_PATH = Path("synthetic_finance.db")


def _ensure_db():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Database 'synthetic_finance.db' not found. Run the database "
            "generator before using the tools."
        )


def _run_single_value_query(sql: str, params: Tuple) -> Union[int, float, str, None]:
    _ensure_db()
    with sqlite3.connect(str(DB_PATH)) as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        return row[0] if row else None


def _run_fetchall(sql: str, params: Tuple) -> List[Tuple]:
    _ensure_db()
    with sqlite3.connect(str(DB_PATH)) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
#                       TOOLS VISIBLE TO THE AGENT                           
# ---------------------------------------------------------------------------

def list_all_obligation_categories() -> List[str]:
    """Return a list with the *names* of all obligation categories that exist in the database."""
    rows = _run_fetchall("SELECT name FROM obligation_categories", ())
    return [r[0] for r in rows]


def get_obligation_category_id(category_name: str) -> int:
    """Return the internal `category_id` that corresponds to the given category name.

    This ID is required by a number of other tools that work with the numeric
    identifier instead of the name.
    """
    val = _run_single_value_query(
        "SELECT category_id FROM obligation_categories WHERE name = ?", (category_name,)
    )
    if val is None:
        raise ValueError(f"Obligation category '{category_name}' not found.")
    return int(val)


def get_category_total_for_year(category_id: int, fiscal_year: int) -> int:
    """Return the *total* amount (in millions) of an obligation category for a specific fiscal year."""
    val = _run_single_value_query(
        """
        SELECT total_amount_mil FROM obligation_totals
        WHERE category_id = ? AND fiscal_year = ?
        """,
        (category_id, fiscal_year),
    )
    if val is None:
        raise ValueError("No total found for the supplied category_id / fiscal_year combination.")
    return int(val)


def list_liability_components(category_id: int, fiscal_year: int) -> List[Tuple[str, int]]:
    """Return *all* component names together with their amounts (in millions)
    for a given obligation category and fiscal year.
    """
    rows = _run_fetchall(
        """
        SELECT component_name, amount_mil FROM liability_components
        WHERE category_id = ? AND fiscal_year = ?
        """,
        (category_id, fiscal_year),
    )
    return [(r[0], int(r[1])) for r in rows]


def get_component_amount(category_id: int, fiscal_year: int, keyword: str) -> int:
    """Return the amount (in millions) of the *first* component whose name contains the given keyword.

    Matching is case-insensitive and uses simple substring containment.
    """
    keyword_lower = keyword.lower()
    rows = _run_fetchall(
        """
        SELECT component_name, amount_mil FROM liability_components
        WHERE category_id = ? AND fiscal_year = ?
        """,
        (category_id, fiscal_year),
    )
    for comp_name, amt in rows:
        if keyword_lower in comp_name.lower():
            return int(amt)
    raise ValueError(
        f"No component containing keyword '{keyword}' found for category_id={category_id}."
    )


def calculate_percentage(part: Union[int, float], whole: Union[int, float], precision: int = 1) -> str:
    """Compute *part / whole* as a percentage and return a formatted string (e.g. '4.1%')."""
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero while computing a percentage.")
    pct = (part / whole) * 100.0
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(pct)

# ---------------------------------------------------------------------------
#                         DISTRACTOR / NOISE TOOLS                           
# ---------------------------------------------------------------------------

def get_market_forecast(year: int) -> str:
    """Return the plain-text market forecast for the specified fiscal year.

    This tool is *not* required to derive the correct answer, but agents may
    call it if they think it is relevant.
    """
    txt = _run_single_value_query(
        "SELECT forecast_text FROM market_forecasts WHERE fiscal_year = ? LIMIT 1", (year,)
    )
    return txt or "No forecast available."


def dump_components_json(category_id: int, fiscal_year: int) -> str:
    """Return the components for a category/year as a JSON-encoded string.

    This duplicate view of the same information provided by
    `list_liability_components` exists purely to enlarge the action space.
    """
    comps = list_liability_components(category_id, fiscal_year)
    as_dict: Dict[str, int] = {name: amt for name, amt in comps}
    return json.dumps(as_dict, indent=2)