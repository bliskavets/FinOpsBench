import sqlite3
from typing import List, Optional

# Path to the **augmented** SQLite database that is created by
# `synthetic_db_generator_augmented.py`.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed via __all__)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple = ()) -> Optional[tuple]:
    """Run *query* with *params* and return the first row (or ``None``)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Run *query* with *params* and return **all** rows as a list."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools (to be wired into a tool-calling agent)
# ---------------------------------------------------------------------------

def list_jurisdictions() -> List[str]:
    """Return every jurisdiction *full-name* that exists in the DB.

    Example: ["federal", "foreign", "local", "state"]
    """
    rows = _fetch_all("SELECT full_name FROM jurisdictions ORDER BY full_name ASC;")
    return [r[0] for r in rows]


def get_total_period_label() -> str:
    """Return whatever period label represents the grand-total row.

    In the augmented DB this is the period whose *start_year* **and** *end_year*
    are NULL.  By exposing a helper instead of hard-coding "total", we add an
    extra indirection hop for the agent.
    """
    row = _fetch_one("SELECT label FROM periods WHERE start_year IS NULL AND end_year IS NULL;")
    if row is None:
        raise ValueError("Total period could not be found in 'periods' table.")
    return row[0]


def get_period_id(label: str) -> int:
    """Translate a *period label* into its internal surrogate primary-key ID."""
    row = _fetch_one("SELECT id FROM periods WHERE label = ?;", (label,))
    if row is None:
        raise ValueError(f"Period label '{label}' not found.")
    return int(row[0])


def get_nol_amount(period_id: int, jurisdiction_full_name: str) -> int:
    """Return the NOL amount (in thousands of USD) for the given composite key."""
    row = _fetch_one(
        """
        SELECT nc.amount
        FROM nol_carryforwards AS nc
        JOIN jurisdictions AS j ON j.code = nc.jurisdiction_id
        WHERE nc.period_id = ? AND j.full_name = ?;
        """,
        (period_id, jurisdiction_full_name),
    )
    if row is None:
        raise ValueError(
            f"Combination of period_id={period_id} and jurisdiction='{jurisdiction_full_name}' not found."
        )
    return int(row[0])


def add_numbers(numbers: List[int]) -> int:
    """Return the arithmetic sum of *numbers* (helper math utility)."""
    return sum(numbers)

# ---------------------------------------------------------------------------
# Decoy / noisy tools – included to increase search space
# ---------------------------------------------------------------------------

def get_tax_credit_amount(period_label: str, credit_type: str) -> int:
    """Return the amount of *tax credit carry-forwards* for a given credit type.

    This has **no bearing** on the question we ultimately care about, but an
    unwary agent may waste calls here.
    """
    row = _fetch_one(
        """
        SELECT t.amount
        FROM tax_credit_carryforwards AS t
        JOIN periods AS p ON p.id = t.period_id
        WHERE p.label = ? AND t.credit_type = ?;
        """,
        (period_label, credit_type),
    )
    if row is None:
        raise ValueError(
            f"No tax credit data found for period='{period_label}', credit_type='{credit_type}'."
        )
    return int(row[0])


def get_glossary_definition(term: str) -> str:
    """Return the glossary definition for *term* (purely informational)."""
    row = _fetch_one("SELECT definition FROM glossary WHERE term = ?;", (term,))
    if row is None:
        raise ValueError(f"Glossary term '{term}' not found.")
    return row[0]

# ---------------------------------------------------------------------------
# Re-export list
# ---------------------------------------------------------------------------
__all__ = [
    # Core tools needed for the *correct* solution
    "list_jurisdictions",
    "get_total_period_label",
    "get_period_id",
    "get_nol_amount",
    "add_numbers",
    # Distraction / supplemental tools
    "get_tax_credit_amount",
    "get_glossary_definition",
]