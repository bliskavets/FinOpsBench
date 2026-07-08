"""
A curated set of helper functions ("tools") that the agent can call to
retrieve information from the synthetic_finance.db SQLite database created
by `synthetic_db_generator.py`.

The tools purposely expose *only* high-level, domain-relevant operations and
never raw SQL.  They are kept granular so that an agent has to assemble the
final answer through more than one hop (e.g., one tool call to fetch the
2019 amount, another to fetch the total, followed by on-the-fly
computation).

All amounts are expressed in millions of U.S. dollars exactly as stored in
the database.
"""

import os
import sqlite3
from typing import List, Dict, Any

_DB_PATH_ENV = "SYNTHETIC_FINANCE_DB_PATH"
_DEFAULT_DB_PATH = "synthetic_finance.db"


def _get_db_path() -> str:
    """Return the path to the SQLite database, checking an env-var override."""
    return os.environ.get(_DB_PATH_ENV, _DEFAULT_DB_PATH)


def _run_query(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to run a read-only SQL query and return all rows."""
    db_path = _get_db_path()
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"SQLite finance DB not found at '{db_path}'. Did you run the generator?"
        )

    con = sqlite3.connect(db_path)
    try:
        cur = con.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_payment_categories() -> List[str]:
    """Return a list of all payment commitment category names available."""
    rows = _run_query("SELECT category FROM payment_commitments ORDER BY category;")
    return [r[0] for r in rows]


def get_available_period_labels() -> List[str]:
    """Return the period labels an agent can use with other tools."""
    # Hard-coded because these are the column names / human labels that map 1-to-1.
    return [
        "2019",
        "2020-2021",
        "2022-2023",
        "thereafter",
        "total",
    ]


# Mapping from human label -> actual SQLite column name
_LABEL_TO_COLUMN = {
    "2019": "y2019",
    "2020-2021": "y2020_21",
    "2020-2021": "y2020_21",  # en-dash variant
    "2022-2023": "y2022_23",
    "2022-2023": "y2022_23",
    "thereafter": "thereafter",
    "total": "total",
}


def get_commitment_for_category_period(category: str, period_label: str) -> float:
    """Return the commitment amount (in millions) for a given category & period.

    Parameters
    ----------
    category : str
        The payment commitment category (case insensitive).
    period_label : str
        One of the labels returned by `get_available_period_labels()`.
    """
    period_label_norm = period_label.strip()
    if period_label_norm not in _LABEL_TO_COLUMN:
        raise ValueError(
            f"Unknown period label '{period_label}'. Call get_available_period_labels() first."
        )

    col = _LABEL_TO_COLUMN[period_label_norm]
    rows = _run_query(
        f"SELECT {col} FROM payment_commitments WHERE LOWER(category)=LOWER(?) LIMIT 1;",
        (category,),
    )
    if not rows:
        raise ValueError(f"Category '{category}' not found in payment commitments table.")

    return float(rows[0][0])


def get_all_commitments_for_category(category: str) -> Dict[str, float]:
    """Return a mapping period_label -> amount for the given category."""
    rows = _run_query(
        "SELECT y2019, y2020_21, y2022_23, thereafter, total FROM payment_commitments "
        "WHERE LOWER(category)=LOWER(?) LIMIT 1;",
        (category,),
    )
    if not rows:
        raise ValueError(f"Category '{category}' not found in payment commitments table.")

    y2019, y2020_21, y2022_23, thereafter, total = rows[0]
    return {
        "2019": float(y2019),
        "2020-2021": float(y2020_21),
        "2022-2023": float(y2022_23),
        "thereafter": float(thereafter),
        "total": float(total),
    }
