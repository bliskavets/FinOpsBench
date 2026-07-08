"""tools_augmented.py
--------------------------------------------------
A richer, task-oriented API that sits on top of the *augmented* synthetic
finance database created by `synthetic_db_generator_augmented.py`.
Each callable in this module is meant to be registered as a tool for an
agentic LLM.  None of the tools expose raw SQL; instead they return concise
Python objects that an LLM can easily reason over.

Some tools are strictly necessary to solve the target question, while others
serve as plausible distractors so that the optimal reasoning chain requires
multiple hops and correct tool selection.
"""
from __future__ import annotations

import sqlite3
from typing import List, Dict, Any

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – *not* exported as a tool
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Run a read-only SQL query against the SQLite DB and return all rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Core tools (useful for the correct reasoning chain)
# ---------------------------------------------------------------------------

def list_share_classes_by_company(company_name: str) -> List[str]:
    """Return the human-readable names of every share class for a company.

    Parameters
    ----------
    company_name : str
        e.g. "Visa Inc." (case-insensitive match)
    """
    rows = _fetchall(
        """
        SELECT class_series FROM share_classes
        WHERE LOWER(company_name) = LOWER(?)
        ORDER BY class_series
        ;
        """,
        (company_name,),
    )
    return [r[0] for r in rows]


def get_dividend_billions(class_series: str, fiscal_year: int) -> float:
    """Return the dividend paid (already expressed in *billions* USD) for a
    given share class and fiscal year.

    If no dividend was declared, 0.0 is returned.
    """
    rows = _fetchall(
        """
        SELECT ds.dividend_billions
        FROM dividends_summary ds
        JOIN share_classes sc ON sc.id = ds.class_id
        WHERE sc.class_series = ? AND ds.fiscal_year = ?
        ;
        """,
        (class_series, fiscal_year),
    )
    if not rows:
        return 0.0
    # In this dataset there will be at most one per key.
    return float(rows[0][0])


def sum_list(numbers: List[float]) -> float:
    """Return the numeric sum of an input list."""
    return float(sum(numbers))


# ---------------------------------------------------------------------------
# *Distractor* tools – plausible but unnecessary for the final answer
# ---------------------------------------------------------------------------

def get_share_count(class_series: str, fiscal_year: int) -> int:
    """Return the number of shares outstanding (noise for the main task)."""
    rows = _fetchall(
        """
        SELECT sc.shares_outstanding
        FROM share_counts sc
        JOIN share_classes c ON c.id = sc.class_id
        WHERE c.class_series = ? AND sc.fiscal_year = ?
        ;
        """,
        (class_series, fiscal_year),
    )
    return int(rows[0][0]) if rows else 0


def list_corporate_actions(class_series: str) -> List[Dict[str, Any]]:
    """Return recent corporate actions for a share class (split, buyback, …).
    Pure distraction relative to the dividend question.
    """
    rows = _fetchall(
        """
        SELECT action_date, action_type, amount
        FROM corporate_actions ca
        JOIN share_classes sc ON sc.id = ca.class_id
        WHERE sc.class_series = ?
        ORDER BY action_date
        ;
        """,
        (class_series,),
    )
    return [
        {"action_date": d, "action_type": t, "amount": a} for (d, t, a) in rows
    ]


def convert_usd_to(currency_code: str, amount_usd: float) -> float:
    """Convert a USD amount into another currency (FX rates table).  Not needed
    for the target question but might tempt an agent into unnecessary work.
    """
    rows = _fetchall(
        "SELECT usd_rate FROM currency_fx WHERE currency_code = ?;",
        (currency_code.upper(),),
    )
    if not rows:
        raise ValueError(f"Unknown currency code: {currency_code}")
    rate = float(rows[0][0])
    return amount_usd / rate
