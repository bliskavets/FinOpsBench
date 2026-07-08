"""tools_augmented.py

Higher-level helper functions ("tools") that an autonomous LLM agent is allowed
to call while solving the financial scenario.  The underlying data live in the
*augmented* SQLite database produced by `synthetic_db_generator_augmented.py`.
Direct SQL access is NOT exposed to the agent – each function offers a small,
purpose-specific slice of information.

Design philosophy
-----------------
1.  Preserve the core tools that are genuinely useful for answering the target
    question (ceded vs. assumed re-insurance premiums).
2.  Force multi-hop reasoning by exposing *per-line-of-business* figures rather
    than the pre-aggregated yearly totals.  To compute the yearly difference an
    agent must therefore:
       a) discover which lines of business exist for a given year/type, then
       b) fetch each partial amount, then
       c) SUM them up separately for ceded and assumed, and finally
       d) subtract.
3.  Add extra, tempting but irrelevant tools so that shallow agents might get
    side-tracked.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict

# ---------------------------------------------------------------------------
# Low-level internal helper – NOT exposed to the agent
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _run_query(query: str, params: tuple = ()) -> List[tuple]:
    """Execute a read-only SQL query against the local SQLite DB."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "synthetic_finance.db not found – run synthetic_db_generator_augmented.py first."  # noqa: E501
        )
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools – available to the agent
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return all fiscal years present in the dataset (descending order)."""
    rows = _run_query("SELECT year FROM fiscal_years ORDER BY year DESC")
    return [r[0] for r in rows]


def list_lines_of_business(year: int, premium_type: str) -> List[str]:
    """List unique lines of business that have data for <year> and <premium_type>.

    premium_type must be either "ceded" or "assumed".
    """
    premium_type = premium_type.lower().strip()
    if premium_type not in {"ceded", "assumed"}:
        raise ValueError("premium_type must be 'ceded' or 'assumed'")

    table = f"{premium_type}_premiums"
    rows = _run_query(
        f"SELECT DISTINCT line_of_business FROM {table} WHERE year = ? ORDER BY line_of_business",
        (year,),
    )
    return [r[0] for r in rows]


def get_premium_amount(year: int, line_of_business: str, premium_type: str) -> int:
    """Return the dollar amount for a single <line_of_business>, <year>, <premium_type>.

    premium_type must be "ceded" or "assumed".
    """
    premium_type = premium_type.lower().strip()
    if premium_type not in {"ceded", "assumed"}:
        raise ValueError("premium_type must be 'ceded' or 'assumed'")

    table = f"{premium_type}_premiums"
    rows = _run_query(
        f"SELECT amount FROM {table} WHERE year = ? AND line_of_business = ?",
        (year, line_of_business),
    )
    if not rows:
        raise ValueError(
            f"No data found for year={year}, line_of_business='{line_of_business}', premium_type='{premium_type}'."
        )
    # There should be exactly one row, but if multiple exist we take the sum to be safe.
    return sum(r[0] for r in rows)


# Convenience aggregation helpers – still require a second hop (subtract)

def sum_yearly_premiums(year: int, premium_type: str) -> int:
    """Return SUM(amount) for the specified year & premium_type.

    This is a *shortcut* tool that an agent *may* choose instead of manually
    iterating through each LOB, but the final answer still requires an extra
    subtraction hop.
    """
    premium_type = premium_type.lower().strip()
    if premium_type not in {"ceded", "assumed"}:
        raise ValueError("premium_type must be 'ceded' or 'assumed'")

    table = f"{premium_type}_premiums"
    rows = _run_query(
        f"SELECT SUM(amount) FROM {table} WHERE year = ?",
        (year,),
    )
    return rows[0][0] or 0


# ---------------------------------------------------------------------------
# Contextual / distractor tools (available but not needed for the final answer)
# ---------------------------------------------------------------------------

def get_direct_premiums(year: int) -> int:
    """Return direct premiums written for the specified year (irrelevant to question)."""
    rows = _run_query(
        "SELECT direct_amount FROM fiscal_years WHERE year = ?",
        (year,),
    )
    if not rows:
        raise ValueError(f"Year {year} not found in fiscal_years table.")
    return rows[0][0]


def get_net_premiums(year: int) -> int:
    """Return net premiums for the specified year (also irrelevant)."""
    rows = _run_query(
        "SELECT net_amount FROM fiscal_years WHERE year = ?",
        (year,),
    )
    if not rows:
        raise ValueError(f"Year {year} not found in fiscal_years table.")
    return rows[0][0]


def describe_metric(metric: str) -> str:
    """Provide a plain-English description of a premium metric name."""
    explanations: Dict[str, str] = {
        "ceded": (
            "Premiums transferred to other insurers to offload risk (ceded premiums)."
        ),
        "assumed": (
            "Premiums accepted from other insurers, along with the associated risk (assumed premiums)."
        ),
        "direct": (
            "Premiums written directly by the company before any reinsurance activity."
        ),
        "net": "Premiums the company ultimately retains after cessions and assumptions.",
    }
    key = metric.lower().strip()
    if key not in explanations:
        raise ValueError(f"Unsupported metric '{metric}'.")
    return explanations[key]


def fetch_noise_note(note_id: int) -> str:
    """Return a row from the totally irrelevant `noise_unrelated` table."""
    rows = _run_query("SELECT note FROM noise_unrelated WHERE id = ?", (note_id,))
    if not rows:
        raise ValueError("No such note in noise_unrelated table.")
    return rows[0][0]
