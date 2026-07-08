import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""
A richer set of **tools** that operate on the *augmented* synthetic_finance.db
created in *Step 5*.  No direct SQL access is exposed to an LLM ‑ instead we
wrap the queries behind safe, task-oriented helper functions.

The tools are intentionally designed so that a user (human or autonomous
agent) must chain several of them together to reach the final solution for the
challenge question (the rental-expense ratio 2005 vs 2004).  A handful of
secondary / "distractor" tools are also provided so that reasoning about which
ones are relevant becomes non-trivial.
"""

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DEFAULT_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level internal helper (NOT exported as a tool)
# ---------------------------------------------------------------------------

def _run_select(query: str, params: Tuple, db_path: Path):
    """Internal helper that returns *all* rows for a given SQL SELECT."""
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# TOOL DEFINITIONS (EXPORTED)
# ---------------------------------------------------------------------------


def get_metric_id(metric_name: str, db_path: Path = DEFAULT_DB_PATH) -> int:
    """Return the primary-key id associated with a metric *name* (e.g. "rental_expense_net")."""
    rows = _run_select(
        "SELECT id FROM metrics WHERE name = ?", (metric_name,), db_path
    )
    if not rows:
        raise ValueError(f"Metric name '{metric_name}' not found in database {db_path}.")
    return int(rows[0][0])


def list_available_years(metric_name: str, db_path: Path = DEFAULT_DB_PATH) -> List[int]:
    """
    For a given metric *name*, return an ordered list of fiscal years for which
    numeric values are stored (regardless of unit / currency).
    """
    metric_id = get_metric_id(metric_name, db_path)
    rows = _run_select(
        "SELECT DISTINCT year FROM metric_values WHERE metric_id = ? ORDER BY year",
        (metric_id,),
        db_path,
    )
    return [int(r[0]) for r in rows]


def get_metric_value_raw(metric_name: str, year: int, db_path: Path = DEFAULT_DB_PATH) -> Dict[str, str]:
    """
    Fetch the **raw** (unconverted) value record for a given metric & year.

    Returns a dictionary with the keys:
        - "value"     : numeric value as stored
        - "unit"      : original measurement unit ("thousand", "million", "billion", …)
        - "currency"  : ISO currency code (e.g. "USD")
    """
    metric_id = get_metric_id(metric_name, db_path)
    rows = _run_select(
        """
        SELECT value, unit, currency
        FROM metric_values
        WHERE metric_id = ? AND year = ?
        """,
        (metric_id, year),
        db_path,
    )
    if not rows:
        raise ValueError(
            f"No entry for metric '{metric_name}' in year {year} inside database {db_path}."
        )
    value, unit, currency = rows[0]
    return {"value": float(value), "unit": unit, "currency": currency}


def convert_unit_to_million(value: float, unit: str, db_path: Path = DEFAULT_DB_PATH) -> float:
    """
    Convert *value* expressed in *unit* so that the returned number is in
    **millions**.  (No currency conversion is performed here.)
    """
    rows = _run_select(
        "SELECT to_million_mul FROM unit_conversions WHERE unit = ?",
        (unit,),
        db_path,
    )
    if not rows:
        raise ValueError(f"Unit '{unit}' is not defined in unit_conversions table.")
    multiplier = float(rows[0][0])
    return value * multiplier


def convert_currency_to_usd(value: float, currency: str, year: int, db_path: Path = DEFAULT_DB_PATH) -> float:
    """
    Convert a *value* denominated in a *currency* to USD using the annual
    average rate stored in the *exchange_rates* table.

    If the currency is already USD, the input value is returned unchanged.
    """
    if currency.upper() == "USD":
        return value

    rows = _run_select(
        "SELECT usd_rate FROM exchange_rates WHERE currency = ? AND year = ?",
        (currency.upper(), year),
        db_path,
    )
    if not rows:
        raise ValueError(
            f"No exchange rate found for currency '{currency}' in year {year} inside {db_path}."
        )
    rate = float(rows[0][0])
    # exchange_rates.usd_rate is "local currency per 1 USD", so we divide to get USD‐equivalent
    return value / rate


# Minor helper that *combines* the two conversions above.

def get_metric_value_in_millions_usd(metric_name: str, year: int, db_path: Path = DEFAULT_DB_PATH) -> float:
    """
    Convenience wrapper that retrieves the stored metric value for (*metric_name*, *year*)
    and returns the figure expressed in *millions of USD*.
    """
    rec = get_metric_value_raw(metric_name, year, db_path)
    value_millions = convert_unit_to_million(rec["value"], rec["unit"], db_path)
    value_usd_millions = convert_currency_to_usd(value_millions, rec["currency"], year, db_path)
    return value_usd_millions


# Utility tool purely for diagnostics / exploration by an agent ----------------

def list_all_metric_names(db_path: Path = DEFAULT_DB_PATH) -> List[str]:
    """Return an alphabetically sorted list of *all* metric names in the database."""
    rows = _run_select("SELECT name FROM metrics ORDER BY name", tuple(), db_path)
    return [r[0] for r in rows]
