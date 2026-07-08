import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple, Optional

"""
Augmented tool set that operates on the richer schema produced by
`synthetic_db_generator_augmented.py`.

Schema recap (see generator for full DDL):
    companies(id, name)
    metrics(id, canonical, description)
    metric_aliases(id, metric_id, alias)
    yearly_metric_values(id, company_id, metric_id, year, value)

The helper / public functions below purposefully break the end-to-end
reasoning process into several hops so that an agent has to:
    1. Explore available metric aliases;
    2. Resolve an alias to the canonical metric name;
    3. (Optionally) pick a company;
    4. Retrieve the metric values for the target years;
    5. Perform the numerical calculation & string formatting.

Additional “distractor” utilities such as `get_random_financial_quote`
are included to increase the branching factor of the search space.
"""


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

DB_FILE = Path("synthetic_finance.db")


def _get_connection(db_path: Path = DB_FILE):
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database not found at {db_path}. Run the DB generator first."
        )
    return sqlite3.connect(db_path)


def _resolve_company_id(conn: sqlite3.Connection, company_name: Optional[str] = None) -> int:
    """Return the *id* of the requested company.

    If *company_name* is *None*, the company with the smallest id is
    returned.  This corresponds to the entity for which the answer is
    embedded (see generator).
    """
    cur = conn.cursor()
    if company_name is None:
        cur.execute("SELECT id FROM companies ORDER BY id ASC LIMIT 1")
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("No companies found in database.")
        return row[0]

    cur.execute("SELECT id FROM companies WHERE name = ?", (company_name,))
    row = cur.fetchone()
    if row is None:
        available = [r[0] for r in cur.execute("SELECT name FROM companies").fetchall()]
        raise ValueError(
            f"Company '{company_name}' not found. Available company names: {available}"
        )
    return row[0]


def _resolve_metric(conn: sqlite3.Connection, alias_or_canonical: str) -> Tuple[int, str]:
    """Resolve *alias_or_canonical* to (metric_id, canonical_name)."""
    cur = conn.cursor()

    # First try exact match on canonical name
    cur.execute("SELECT id, canonical FROM metrics WHERE canonical = ?", (alias_or_canonical,))
    row = cur.fetchone()
    if row:
        return int(row[0]), row[1]

    # Fallback to alias table (case-insensitive search for flexibility)
    cur.execute(
        """
        SELECT m.id, m.canonical
        FROM metric_aliases a
        JOIN metrics m ON m.id = a.metric_id
        WHERE LOWER(a.alias) = LOWER(?)
        """,
        (alias_or_canonical,),
    )
    row = cur.fetchone()
    if row:
        return int(row[0]), row[1]

    # Nothing found
    raise ValueError(
        f"Metric '{alias_or_canonical}' could not be resolved to a canonical metric name."
    )


# ---------------------------------------------------------------------------
# Public tools exposed to an agent
# ---------------------------------------------------------------------------

def list_all_companies() -> List[str]:
    """Return all company names registered in the synthetic database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name ASC")
        return [r[0] for r in cur.fetchall()]


def list_all_metric_aliases() -> List[str]:
    """Return every metric alias stored, useful for discovering terminology."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT alias FROM metric_aliases ORDER BY alias ASC")
        return [r[0] for r in cur.fetchall()]


def resolve_metric_alias(alias: str) -> str:
    """Translate a free-form *alias* into the canonical metric name.

    Raises ValueError if the alias is unknown.
    """
    with _get_connection() as conn:
        _id, canonical = _resolve_metric(conn, alias)
        return canonical


def get_metric_value(
    metric_alias_or_canonical: str,
    year: int,
    company_name: Optional[str] = None,
) -> float:
    """Retrieve *value* for (*company*, *metric*, *year*).

    If *company_name* is *None*, the primary company (first id) is used.
    *metric_alias_or_canonical* may be either the canonical string or any
    known alias – it will be resolved internally.
    """
    with _get_connection() as conn:
        metric_id, _canon = _resolve_metric(conn, metric_alias_or_canonical)
        company_id = _resolve_company_id(conn, company_name)

        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM yearly_metric_values
            WHERE company_id = ? AND metric_id = ? AND year = ?
            """,
            (company_id, metric_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No value found for metric='{metric_alias_or_canonical}', year={year}, company={company_name or '[default]'}"
            )
        return float(row[0])


def get_metric_values_for_years(
    metric_alias_or_canonical: str,
    years: List[int],
    company_name: Optional[str] = None,
) -> Dict[int, float]:
    """Bulk helper: return mapping {year: value} for the requested *years*."""
    return {
        yr: get_metric_value(metric_alias_or_canonical, yr, company_name) for yr in years
    }


# ---------------------------------------------------------------------------
# Generic numeric helpers (carry-overs from the basic toolset)
# ---------------------------------------------------------------------------

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute percentage change from *old_value* → *new_value*."""
    if old_value == 0:
        raise ValueError("old_value cannot be zero when calculating percentage change.")
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, round_to: int = 0) -> str:
    """Format a float as percentage string, keeping sign and rounding."""
    rounded = round(value, round_to)
    if round_to == 0:
        rounded = int(rounded)
    return f"{rounded}%"


# ---------------------------------------------------------------------------
# Fun / distractor utilities
# ---------------------------------------------------------------------------

_QUOTES = [
    "Cash is king, but leverage is the jester.",
    "In the long run, markets are weighing machines, not voting machines.",
    "Discounted cash-flow is the telescope of valuation; clear yet often mis-aimed.",
]


def get_random_financial_quote() -> str:
    """Return a random finance-related aphorism (irrelevant to the task)."""
    import random

    return random.choice(_QUOTES)
