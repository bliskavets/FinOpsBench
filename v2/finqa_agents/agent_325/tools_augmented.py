import sqlite3
from typing import Optional, Dict, List, Tuple

"""
Augmented toolset that operates on the **augmented** synthetic_finance.db.
The idea is to expose a slightly lower-level API than the minimal toolset so
that agentic models have to chain multiple calls to arrive at the desired
numbers.  Additional distracting helper tools are provided as well.

Key design choices:
1.  The value the agent ultimately needs (effects_foreign_ops_tax_credits for
    the years 2004 & 2006, metric='annual') requires *three* hops:
       a. obtain the effect_type_id from its code
       b. obtain the year_id from the calendar year
       c. obtain the numeric value via both ids & the metric name
2.  Common calculation helpers are retained but nothing returns the final
    answer in a single call.
3.  Several decoy tools are introduced (quarterly averages, macro indicators)
    that are irrelevant for the question but perfectly plausible.
"""

DB_PATH = "synthetic_finance.db"  # default path – generator writes here

# ---------------------------------------------------------------------------
# Low-level DB helpers (internal)
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[str] = None):
    """Return a SQLite connection (caller must close)."""
    return sqlite3.connect(db_path or DB_PATH)


# ---------------------------------------------------------------------------
# Lookup tools (IDs)
# ---------------------------------------------------------------------------

def get_effect_type_id(effect_code: str, *, db_path: Optional[str] = None) -> int:
    """Return the primary-key id for a given effect code (e.g. 'statutory_us_income_tax_rate')."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id FROM effect_types WHERE code = ?", (effect_code,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown effect code: {effect_code}")
    return row[0]


def get_year_id(calendar_year: int, *, db_path: Optional[str] = None) -> int:
    """Translate a calendar year (e.g. 2006) to its surrogate key in the years table."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id FROM years WHERE year = ?", (calendar_year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Year {calendar_year} not present in DB")
    return row[0]

# ---------------------------------------------------------------------------
# Value retrieval tools
# ---------------------------------------------------------------------------

def get_effect_value_by_ids(effect_type_id: int, year_id: int, metric: str = "annual", *, db_path: Optional[str] = None) -> float:
    """Retrieve the numeric value from effect_values given two foreign keys and the metric name."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
          FROM effect_values
         WHERE effect_type_id = ?
           AND year_id       = ?
           AND metric        = ?
        """,
        (effect_type_id, year_id, metric),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No value found for the provided identifiers and metric")
    return row[0]


def get_annual_effect_value(effect_code: str, year: int, *, db_path: Optional[str] = None) -> float:
    """Higher-level helper that internally uses the ID tools to fetch an *annual* metric value."""
    et_id = get_effect_type_id(effect_code, db_path=db_path)
    yr_id = get_year_id(year, db_path=db_path)
    return get_effect_value_by_ids(et_id, yr_id, "annual", db_path=db_path)


# ---------------------------------------------------------------------------
# Calculation helpers (remain unchanged)
# ---------------------------------------------------------------------------

def compute_absolute_change(new_value: float, old_value: float) -> float:
    """Simple difference: new − old"""
    return new_value - old_value


def compute_percentage_change(new_value: float, old_value: float) -> float:
    """Percentage change from old → new.  Formula: ((new−old)/|old|)×100"""
    if old_value == 0:
        raise ZeroDivisionError("old_value is zero – cannot compute % change")
    return ((new_value - old_value) / abs(old_value)) * 100.0

# ---------------------------------------------------------------------------
# Decoy / distracting tools (not needed for the correct solution)
# ---------------------------------------------------------------------------

def get_quarterly_average(effect_code: str, year: int, *, db_path: Optional[str] = None) -> float:
    """
    Return the arithmetic average of the four quarterly metrics for a given effect_code/year.
    This is a plausible-looking but irrelevant helper for the target question.
    """
    et_id = get_effect_type_id(effect_code, db_path=db_path)
    yr_id = get_year_id(year, db_path=db_path)
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value FROM effect_values
         WHERE effect_type_id = ? AND year_id = ? AND metric LIKE 'quarterly_%'
        """,
        (et_id, yr_id),
    )
    rows = cur.fetchall()
    conn.close()
    if not rows:
        raise ValueError("No quarterly data present for the provided parameters")
    values = [r[0] for r in rows]
    return sum(values) / len(values)


def list_available_effect_codes(*, db_path: Optional[str] = None) -> List[str]:
    """Return all effect codes present (useful but potentially noisy)."""
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT code FROM effect_types")
    codes = [row[0] for row in cur.fetchall()]
    conn.close()
    return codes


def get_macro_indicator(year: int, indicator: str = "gdp", *, db_path: Optional[str] = None) -> float:
    """
    Fetch a macro-economic indicator (GDP, CPI, unemployment_rate) for a year.
    Entirely unrelated to the question, serves as a red herring.
    """
    if indicator not in {"gdp", "cpi", "unemployment_rate"}:
        raise ValueError("Invalid macro indicator requested")
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(f"SELECT {indicator} FROM economy_indicators WHERE year = ?", (year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Indicator/year combo not found")
    return row[0]
