import sqlite3
from pathlib import Path
from typing import List, Union, Tuple

"""
Augmented tools wrapping the richer SQLite database produced by
`synthetic_db_generator_augmented.py`.

The design purposefully forces an agent to chain **multiple** tool calls in
order to arrive at the final answer.  Direct access to the DB is not exposed;
all querying goes through the helper functions below.

DB schema reminder (relevant tables only):
    companies(id, name)
    statements(id, company_id, statement_type)
    line_items(id, statement_id, item_name)
    financial_data(id, line_item_id, fiscal_year, value)

Important implementation notes:
    * All textual comparisons are done case-insensitively.
    * A single global connection is **not** kept open.  Each helper opens its
      own connection so that these functions remain side-effect free and
      concurrency-safe.
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Private (non-tool) helpers
# ---------------------------------------------------------------------------

def _execute(query: str, params: Tuple = ()) -> List[tuple]:
    """Run a read-only query against the SQLite DB and return all rows."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return [tuple(r) for r in rows]

# ---------------------------------------------------------------------------
# Public tool functions exposed to the agent
# ---------------------------------------------------------------------------

def search_company_names(keyword: str) -> List[str]:
    """Return a list of *all* company names containing the given keyword (case-insensitive).

    Example::
        >>> search_company_names("duke")
        ["duke realty corporation"]
    """
    rows = _execute(
        "SELECT name FROM companies WHERE LOWER(name) LIKE '%' || LOWER(?) || '%'", (keyword,)
    )
    return [r[0] for r in rows]


def get_company_income_statement(company_name: str) -> int:
    """Return the *statement_id* of the income statement for the supplied company.

    Raises a ValueError if no matching company or statement exists.  The
    returned integer acts as an opaque handle for follow-up queries.
    """
    # 1) locate company id
    rows = _execute("SELECT id FROM companies WHERE LOWER(name)=LOWER(?)", (company_name,))
    if not rows:
        raise ValueError(f"Company '{company_name}' not found.")
    (company_id,) = rows[0]

    # 2) locate its income statement (we assume exactly one per company)
    rows = _execute(
        """
        SELECT id FROM statements
        WHERE company_id=? AND statement_type='income_statement'
        """,
        (company_id,),
    )
    if not rows:
        raise ValueError(f"No income statement for '{company_name}'.")
    (statement_id,) = rows[0]
    return statement_id


def list_income_statement_line_items(statement_id: int) -> List[str]:
    """Return all line-item names (strings) belonging to the given income statement."""
    rows = _execute(
        "SELECT item_name FROM line_items WHERE statement_id=? ORDER BY item_name", (statement_id,)
    )
    return [r[0] for r in rows]


def get_numeric_value(statement_id: int, line_item_name: str, fiscal_year: int) -> float:
    """Fetch the numeric *value* for the requested line item / year combination.

    The lookup is case-insensitive on the `line_item_name`.
    Raises ValueError if the tuple does not exist.
    """
    # 1) line_item_id
    row = _execute(
        """
        SELECT id FROM line_items
        WHERE statement_id=? AND LOWER(item_name)=LOWER(?)
        """,
        (statement_id, line_item_name),
    )
    if not row:
        raise ValueError("Line item not found in the specified statement.")
    (line_item_id,) = row[0]

    # 2) numeric value
    row = _execute(
        """
        SELECT value FROM financial_data
        WHERE line_item_id=? AND fiscal_year=?
        """,
        (line_item_id, fiscal_year),
    )
    if not row:
        raise ValueError("No data for the requested year.")
    (val,) = row[0]
    return float(val)

# ---------------------------------------------------------------------------
# Generic arithmetic / formatting helpers (also exposed as tools)
# ---------------------------------------------------------------------------

def calculate_percentage_ratio(numerator: Union[int, float], denominator: Union[int, float]) -> float:
    """Return *numerator / denominator* expressed as a percentage (e.g. 94.9)."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; cannot divide by zero.")
    return float(numerator) / float(denominator) * 100.0


def format_ratio_as_percentage(value: Union[int, float], decimals: int = 1) -> str:
    """Convert a numeric percentage to a formatted string with a trailing % sign.

    Example::
        >>> format_ratio_as_percentage(94.876)
        '94.9%'
    """
    pattern = f"{{:.{decimals}f}}%"
    return pattern.format(value)

# ---------------------------------------------------------------------------
# "Distractor" helper – not useful for the current question but might tempt
# an unwary agent.
# ---------------------------------------------------------------------------

def get_random_metric(company_name: str, year: int) -> float:
    """Return a *random* metric value unrelated to the question.

    This tool serves as a decoy; relying on it will not help in computing the
    requested percentage.
    """
    import random

    # produce a deterministic pseudo-random value so that unit tests are stable
    random.seed(hash((company_name.lower(), year)) % (2 ** 32))
    return random.uniform(10_000, 90_000)
