import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
A richer toolset that sits on top of the augmented finance database created
by `synthetic_db_generator_augmented.py`.

Design goals
------------
1.  Make the *relevant* information accessible but not in a single hop so
    that an LLM-agent has to chain several tool calls.
2.  Add a handful of completely **irrelevant** tools that look enticing but
    will not help in answering the target question.
"""

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level internal helpers (NOT exposed directly to the agent)
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Utility wrapper to run a read-only SQL query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# TOOLS – These functions are visible to the LLM-agent
# ---------------------------------------------------------------------------

def list_business_units(company: str = "Zimmer Holdings Inc.") -> List[str]:
    """Return all business unit names that belong to the given company."""
    rows = _run_query(
        """
        SELECT bu.name
        FROM business_units AS bu
        JOIN companies AS c ON c.id = bu.company_id
        WHERE c.name = ?
        ORDER BY bu.id
        """,
        (company,),
    )
    return [r[0] for r in rows]


def get_expense_for_unit(unit_name: str, category_name: str, year: int) -> float:
    """Return the expense (in millions) for a single BU / category / year.

    If no row exists the function raises a ValueError so that the calling
    agent must handle the exception or avoid invalid requests.
    """
    rows = _run_query(
        """
        SELECT e.amount_millions
        FROM expenses AS e
        JOIN business_units AS bu   ON bu.id  = e.business_unit_id
        JOIN categories      AS cat ON cat.id = e.category_id
        WHERE bu.name = ? AND cat.name = ? AND e.year = ?
        """,
        (unit_name, category_name, year),
    )
    if not rows:
        raise ValueError(
            f"No expense found for unit '{unit_name}', category '{category_name}', year {year}."
        )
    # There should be exactly one row – data model guarantees uniqueness.
    return float(rows[0][0])


def get_expenses_by_category_year(category_name: str, year: int) -> List[Tuple[str, float]]:
    """Return *all* (business_unit, amount) rows for the given category/year."""
    rows = _run_query(
        """
        SELECT bu.name, e.amount_millions
        FROM expenses AS e
        JOIN business_units AS bu   ON bu.id  = e.business_unit_id
        JOIN categories      AS cat ON cat.id = e.category_id
        WHERE cat.name = ? AND e.year = ?
        ORDER BY bu.id
        """,
        (category_name, year),
    )
    return [(name, float(amt)) for name, amt in rows]


def aggregate_amounts(amounts: List[float]) -> float:
    """Return the numeric sum of a list of floats."""
    return float(sum(amounts))


def compute_percent_change(old_value: float, new_value: float) -> float:
    """Compute the percent change from *new_value* to *old_value*.

    Formula: ((old – new) / new) * 100.0
    A positive result means the figure decreased from old to new, mirroring
    the convention used in the original solution script.
    """
    return ((old_value - new_value) / new_value) * 100.0

# ---------------------------------------------------------------------------
# Distractor tools – tempting, but useless for the target task
# ---------------------------------------------------------------------------

def get_currency_rate(currency: str, year: int) -> float:
    """Return the stored FX rate against USD for the given currency and year.

    This tool is *completely irrelevant* for the question we want an agent to
    solve, but it exists to add noise to the tool landscape.
    """
    rows = _run_query(
        """
        SELECT usd_rate
        FROM currency_rates
        WHERE currency = ? AND year = ?
        """,
        (currency.upper(), year),
    )
    if not rows:
        raise ValueError(f"FX rate for {currency}/{year} not found.")
    return float(rows[0][0])


def convert_to_usd(amount_local: float, currency: str, year: int) -> float:
    """Convert a local-currency amount into USD using the stored FX rate."""
    rate = get_currency_rate(currency, year)
    return amount_local / rate
