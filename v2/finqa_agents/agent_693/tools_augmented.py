import sqlite3
from pathlib import Path
from typing import List, Dict, Any

"""
Augmented high-level tools that expose curated access paths to the richer
`synthetic_finance.db` created by *synthetic_db_generator_augmented.py*.

The low-level schema is purposely noisy; these helpers shelter an agent from
having to know SQL while remaining granular enough to require multi-step
reasoning.  Only a subset of the tools is actually required to solve the task
(deriving the income-to-capital ratio for Bermuda subsidiaries in 2009).  A
few additional utilities are provided as plausible distractions.
"""

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ======================================================================
# Internal helpers (NOT exposed to the agent) ---------------------------
# ======================================================================

def _get_connection():
    return sqlite3.connect(DB_PATH)


def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    with _get_connection() as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: tuple = ()) -> Any:
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError(f"No data found for params={params}")
    if len(rows) > 1:
        raise ValueError("Expected a single row but got many – refine query.")
    return rows[0][0]


# ======================================================================
# PUBLIC TOOLS ----------------------------------------------------------
# ======================================================================

# --- Stage 1: Discovery ------------------------------------------------

def list_subsidiaries_in_region(region: str) -> List[str]:
    """Return *names* of all subsidiaries that belong to the given region."""
    rows = _fetchall(
        "SELECT name FROM subsidiaries WHERE LOWER(region) = LOWER(?) ORDER BY name",
        (region,),
    )
    return [r[0] for r in rows]


# --- Stage 2: Retrieve granular metrics --------------------------------

def get_statutory_capital_surplus_for_subsidiary(subsidiary_name: str, year: int) -> float:
    """Capital & surplus (millions USD) for a specific subsidiary and fiscal year."""
    query = (
        "SELECT fm.value FROM financial_metrics fm "
        "JOIN subsidiaries s ON s.id = fm.subsidiary_id "
        "WHERE s.name = ? AND fm.fiscal_year = ? AND fm.metric = 'statutory_capital_surplus'"
    )
    return _fetchone(query, (subsidiary_name, year))


def get_statutory_net_income_for_subsidiary(subsidiary_name: str, year: int) -> float:
    """Net income (millions USD) for a specific subsidiary and fiscal year."""
    query = (
        "SELECT fm.value FROM financial_metrics fm "
        "JOIN subsidiaries s ON s.id = fm.subsidiary_id "
        "WHERE s.name = ? AND fm.fiscal_year = ? AND fm.metric = 'statutory_net_income'"
    )
    return _fetchone(query, (subsidiary_name, year))


# --- Stage 3: Computation utilities -----------------------------------

def compute_income_to_capital_ratio(net_income_total: float, capital_total: float, *, as_string: bool = True):
    """Given totals, compute the percentage ratio (rounded to 1 decimal)."""
    if capital_total == 0:
        raise ZeroDivisionError("Capital total is zero – cannot divide.")
    ratio = round((net_income_total / capital_total) * 100, 1)
    if as_string:
        return f"{int(ratio) if ratio.is_integer() else ratio}%"
    return ratio


# ----------------------------------------------------------------------
#  DEC0Y / supplementary tools  (not required for the official solution)
# ----------------------------------------------------------------------

def get_currency_rate(year: int, currency: str) -> float:
    """Return the USD conversion rate for a given currency and year (decoy)."""
    return _fetchone(
        "SELECT usd_rate FROM currency_rates WHERE year = ? AND currency = ?",
        (year, currency.upper()),
    )


def convert_usd_to_currency(amount_usd: float, year: int, currency: str) -> float:
    """
    Convert a USD amount into the target currency using the stored rate.  Provided
    for realism; *not* necessary for answering the target question.
    """
    rate = get_currency_rate(year, currency)
    return amount_usd / rate


def get_regulatory_buffer_for_subsidiary(subsidiary_name: str, year: int) -> Dict[str, float]:
    """Return the solvency buffer requirements (decoy)."""
    rows = _fetchall(
        "SELECT rb.required_pct, rb.buffer_amt FROM regulatory_buffers rb "
        "JOIN subsidiaries s ON s.id = rb.subsidiary_id "
        "WHERE s.name = ? AND rb.fiscal_year = ?",
        (subsidiary_name, year),
    )
    if not rows:
        raise ValueError("No regulatory buffer found.")
    pct, amt = rows[0]
    return {"required_pct": pct, "buffer_amt": amt}


__all__ = [
    # Core tools
    "list_subsidiaries_in_region",
    "get_statutory_capital_surplus_for_subsidiary",
    "get_statutory_net_income_for_subsidiary",
    "compute_income_to_capital_ratio",
    # Decoys
    "get_currency_rate",
    "convert_usd_to_currency",
    "get_regulatory_buffer_for_subsidiary",
]
