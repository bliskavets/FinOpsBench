import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple = ()):
    """Utility that runs a SELECT returning a single scalar value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no results")
        return row[0]

# ---------------------------------------------------------------------------
# Public tools that an agent can call
# ---------------------------------------------------------------------------

def get_total_tier1_common_under_basel3():
    """Return the amount (in millions) of Tier 1 Common Equity under Basel III.
    Source: capital_components table, component == 'Tier1Common_Basel3'."""
    return _fetch_single_value(
        "SELECT amount_millions FROM capital_components WHERE component = ?;",
        ("Tier1Common_Basel3",),
    )

def get_current_tier1_common_ratio():
    """Return the firm’s current Tier 1 common equity ratio (percent) calculated
    under the Basel III Standardised approach. Source: basel_ratios table."""
    return _fetch_single_value(
        "SELECT ratio_pct FROM basel_ratios WHERE approach = ?;",
        ("Basel3_Standardised",),
    )

def get_minimum_required_ratio():
    """Return the minimum Tier 1 common equity ratio (percent) required under
    Basel III – 6.5 %. Source: basel_ratios table."""
    return _fetch_single_value(
        "SELECT ratio_pct FROM basel_ratios WHERE approach = ?;",
        ("Minimum_Requirement",),
    )

def get_addback_of_basel1_deductions():
    """Return the add-back amount (in millions) that reflects Basel I deductions
    re-introduced under Basel III. Source: capital_components table."""
    return _fetch_single_value(
        "SELECT amount_millions FROM capital_components WHERE component = ?;",
        ("Addback_Basel1_Deductions",),
    )