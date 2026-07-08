"""tools_augmented.py – Abstractions for the *augmented* synthetic_finance.db

Every public function in this module is meant to be callable by an LLM-based
agent.  The functions purposely hide the underlying SQL so that the agent can
focus on *what* information it needs instead of *how* to query a relational
store.

The augmented schema (see synthetic_db_generator_augmented.py) has two tables:

    – metrics(metric_id PK, metric_name UNIQUE)
    – yearly_metric_values(id PK, metric_id FK, fiscal_year, amount)

The helper functions below provide a small but expressive API to navigate that
schema.  They enable multi-step reasoning paths while also adding a few
irrelevant (but realistic) branches that could mislead an insufficiently
careful agent.
"""
from __future__ import annotations

import sqlite3
from typing import List, Union, Dict

DB_PATH = "synthetic_finance.db"  # Expected location of the SQLite DB.

# ---------------------------------------------------------------------------
# Internal helpers – NOT exposed to the agent.
# ---------------------------------------------------------------------------

def _connect():
    """Return a context-managed SQLite connection (read-only pragmas set)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # Ensure no accidental writes from tools (safety):
    conn.execute("PRAGMA query_only = TRUE;")
    return conn


def _run_query(sql: str, params: Union[tuple, list] = ()) -> List[sqlite3.Row]:
    with _connect() as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public API – these are the *only* entry-points an agent can call.
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[str]:
    """Return every metric name present in the database (alphabetical order)."""
    rows = _run_query("SELECT metric_name FROM metrics ORDER BY metric_name ASC;")
    return [r["metric_name"] for r in rows]


def list_fiscal_years_for_metric(metric_name: str) -> List[int]:
    """Given *metric_name*, return the fiscal years for which a numeric value
    exists (descending order).
    """
    sql = (
        """
        SELECT y.fiscal_year
        FROM yearly_metric_values AS y
        JOIN metrics               AS m USING(metric_id)
        WHERE m.metric_name = ?
        ORDER BY y.fiscal_year DESC;
        """
    )
    rows = _run_query(sql, (metric_name,))
    return [r["fiscal_year"] for r in rows]


def get_metric_amount(metric_name: str, fiscal_year: int) -> float:
    """Return the *amount* recorded for *metric_name* in *fiscal_year*.

    Raises ValueError if the combination does not exist – this helps an agent
    surface data-quality issues early instead of propagating silent `None`s.
    """
    sql = (
        """
        SELECT y.amount
        FROM yearly_metric_values AS y
        JOIN metrics AS m USING(metric_id)
        WHERE m.metric_name = ? AND y.fiscal_year = ?;
        """
    )
    rows = _run_query(sql, (metric_name, fiscal_year))
    if not rows:
        raise ValueError(f"No amount recorded for '{metric_name}' in {fiscal_year}.")
    return rows[0]["amount"]

# Convenience wrappers -------------------------------------------------------
# These make common finance KPIs explicit yet still require at least one extra
# hop to compute ratios – encouraging the agent to chain calls.

_STOCK_COMP_METRIC = "stock_based_compensation"
_STOCK_COMP_TAX_BENEFIT_METRIC = "income_tax_benefit_on_stock_comp"
_MARKETING_TAX_BENEFIT_METRIC = "income_tax_benefit_marketing"  # Distraction


def get_stock_based_compensation(year: int) -> float:
    """Pre-tax stock-based compensation expense for *year* (USD millions)."""
    return get_metric_amount(_STOCK_COMP_METRIC, year)


def get_income_tax_benefit_on_stock_comp(year: int) -> float:
    """Income-tax benefit attached to stock-based compensation (may be negative)."""
    return get_metric_amount(_STOCK_COMP_TAX_BENEFIT_METRIC, year)

# A distraction tool: --------------------------------------------------------

def get_marketing_tax_benefit(year: int) -> float:
    """Return the income-tax benefit related to marketing expense.

    This tool exists only to widen the search space; it is *not* needed to
    answer the audit question but an agent unaware of the subtle difference
    between compensation-related and marketing-related tax benefits might call
    it and obtain the wrong denominator.
    """
    return get_metric_amount(_MARKETING_TAX_BENEFIT_METRIC, year)

# ---------------------------------------------------------------------------
# A helper that aggregates *all* public callables for easy registration with
# an LLM framework (e.g. smol-agents).  This is optional but convenient.
# ---------------------------------------------------------------------------

def _list_public_tools() -> Dict[str, callable]:
    """Return a mapping *name → function* for every public tool in this module."""
    public_ns = {
        k: v
        for k, v in globals().items()
        if callable(v) and not k.startswith("_")
    }
    return public_ns

# Optional – allows `python -m tools_augmented` to quickly inspect available tools.
if __name__ == "__main__":
    print("Available tools:\n" + "\n".join(sorted(_list_public_tools().keys())))
