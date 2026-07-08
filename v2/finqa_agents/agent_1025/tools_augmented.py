import os
import sqlite3
from typing import List, Union

"""tools_augmented.py
A richer set of abstractions placed on top of the *augmented* synthetic
financial-reporting database.  Every function exposed here can be used by an
LLM-style agent through the smol-agents Tool interface.

Design goals for this module:
1.  Keep the interface human-readable (each tool has a clear purpose and a docstring).
2.  Force multi-hop reasoning: retrieving the target numeric figure now requires
    at least two database look-ups (statement → line-item → value) instead of
    a single SELECT.
3.  Inject several benign “decoy” tools unrelated to the final answer so that
    the agent must pick the correct chain of calls.
"""

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as agent tools)                              |
# ---------------------------------------------------------------------------

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _require_db_exists():
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(  # pragma: no cover – easier debugging
            f"Database file '{_DB_PATH}' not found. Did you run the DB generator?"
        )


def _fetch_single_value(query: str, params: tuple) -> Union[int, float, str]:
    """Run a query expected to yield exactly one row with one column."""
    _require_db_exists()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("Specified data not present in the database.")
    return row[0]


def _fetch_list(query: str, params: tuple = ()) -> List[tuple]:
    """Run a query that returns multiple rows."""
    _require_db_exists()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Agent-visible tools                                                         |
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return a list of all companies that have cash-flow statements."""
    rows = _fetch_list(
        "SELECT DISTINCT company FROM financial_statements ORDER BY company;", ()
    )
    return [r[0] for r in rows]


def list_cash_flow_years(company: str) -> List[int]:
    """Return the fiscal years for which the given company has a cash-flow statement."""
    rows = _fetch_list(
        """SELECT year FROM financial_statements
            WHERE company = ? AND statement_type = 'cash_flow'
            ORDER BY year;""",
        (company,),
    )
    return [int(r[0]) for r in rows]


def get_cash_flow_statement_id(company: str, year: int) -> int:
    """Return the internal statement_id for a company's cash-flow statement in a given year."""
    return int(
        _fetch_single_value(
            """SELECT statement_id FROM financial_statements
                WHERE company = ? AND year = ? AND statement_type = 'cash_flow';""",
            (company, year),
        )
    )


def get_line_item_id(line_item_name: str) -> int:
    """Return the unique identifier of a cash-flow line item given its name."""
    return int(
        _fetch_single_value(
            "SELECT line_item_id FROM cash_flow_line_items WHERE name = ?;",
            (line_item_name,),
        )
    )


def get_cash_flow_value(statement_id: int, line_item_id: int) -> float:
    """Return the numeric value (in millions) for a specific line item within a statement."""
    return float(
        _fetch_single_value(
            """SELECT value FROM cash_flow_values
                WHERE statement_id = ? AND line_item_id = ?;""",
            (statement_id, line_item_id),
        )
    )


# Convenience wrapper (single-hop) – may mislead an incautious agent
# -------------------------------------------------------------------

def get_cash_flow_value_by_name(company: str, year: int, line_item_name: str) -> float:
    """Directly fetch a cash-flow value given the human-readable identifiers.

    WARNING (for the agent):  While this function provides a shorter path, it
    internally performs two joins and may be slightly slower.  It is offered
    mainly to increase the tool surface – the optimal reasoning path might or
    might not rely on it.
    """
    stmt_id = get_cash_flow_statement_id(company, year)
    li_id = get_line_item_id(line_item_name)
    return get_cash_flow_value(stmt_id, li_id)


# Domain-agnostic utility tools
# -------------------------------------------------------------------

def compute_percentage_change(new_value: float, old_value: float) -> str:
    """Return the percentage change (rounded to a whole percent) from old_value → new_value."""
    if old_value == 0:
        raise ValueError("Cannot compute percentage change from a zero base value.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{round(pct)}%"


# ----------------------------- Distractor tools -----------------------------

def get_free_cash_flow(company: str, year: int) -> float:
    """Return a *placeholder* free-cash-flow figure (intentionally irrelevant for our task)."""
    return get_cash_flow_value_by_name(company, year, "Free cash flow")


def list_line_items() -> List[str]:
    """Return all available cash-flow line-item names. Useful, but mostly noisy."""
    rows = _fetch_list("SELECT name FROM cash_flow_line_items ORDER BY name;")
    return [r[0] for r in rows]
