import sqlite3
from typing import Dict, List, Optional

"""
A richer toolset built on top of the *augmented* synthetic_finance.db.
The functions purposely expose overlapping and sometimes redundant
information so that an agent has to decide which tools (and paths) are the
most appropriate to reach the correct answer.

Only a subset of these tools is actually necessary for the optimal plan,
but extra utilities are provided to increase the search space and create
potential “traps”.
"""

DB_PATH = "synthetic_finance.db"  # Same location used by the DB generator

# ---------------------------------------------------------------------------
# Low-level helpers (kept private)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple = ()) -> Optional[float]:
    """Run `query` expected to return a single (possibly NULL) numeric cell."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public — core utilities
# ---------------------------------------------------------------------------

def list_commitment_categories() -> List[str]:
    """Return all commitment category names ordered alphabetically."""
    rows = _fetch_all("SELECT name FROM commitment_categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def list_year_groups() -> List[str]:
    """Return all year-group labels (e.g. "2012", "total", …)."""
    rows = _fetch_all("SELECT label FROM financial_year_groups ORDER BY id;")
    return [r[0] for r in rows]


def get_amount_for_category_and_year_group(category: str, year_group: str) -> Optional[float]:
    """Retrieve the numeric amount (in millions) for *exact* category+year pair.
    Returns None if the pair does not exist (i.e. amount not disclosed).
    """
    value = _fetch_one(
        """
        SELECT a.amount
        FROM commitment_amounts AS a
        JOIN commitment_categories  AS c ON c.id = a.category_id
        JOIN financial_year_groups AS y ON y.id = a.year_group_id
        WHERE lower(c.name) = lower(?) AND lower(y.label) = lower(?);
        """,
        (category, year_group),
    )
    return None if value is None else float(value)


def get_explicit_total_amount(category: str) -> float:
    """Return the amount stored in the DB row where year_group == "total"."""
    value = get_amount_for_category_and_year_group(category, "total")
    if value is None:
        raise ValueError(f"No explicit 'total' row for category '{category}'.")
    return value


def aggregate_amount_across_years(category: str, include_later: bool = True) -> float:
    """Sum amounts for the requested category across *all* individual year buckets
    *except* the special group labelled "total".

    Args:
        category: Category name.
        include_later: Whether to include the bucket "later" in the aggregation.
                       Turning this off provides a noisy variant of the figure.
    """
    excluded = ["total"]
    if not include_later:
        excluded.append("later")
    placeholders = ",".join(["?"] * len(excluded))

    query = f"""
        SELECT SUM(a.amount)
        FROM commitment_amounts AS a
        JOIN commitment_categories  AS c ON c.id = a.category_id
        JOIN financial_year_groups AS y ON y.id = a.year_group_id
        WHERE lower(c.name) = lower(?) AND y.label NOT IN ({placeholders});
    """
    params = (category, *excluded)
    value = _fetch_one(query, params)
    if value is None:
        raise ValueError(f"No data found for category '{category}'.")
    return float(value)


# ---------------------------------------------------------------------------
# Public — generic helpers (can be reused across tasks)
# ---------------------------------------------------------------------------

def calculate_percentage(part: float, whole: float, rounding: int = 0) -> str:
    """Return formatted percentage like "46%" or "46.3%"."""
    if whole == 0:
        raise ValueError("Cannot compute percentage with denominator 0.")
    pct = (part / whole) * 100
    pct = round(pct, rounding) if rounding else round(pct)
    fmt = f"{pct}" if rounding else f"{int(pct)}"
    return f"{fmt}%"

# ---------------------------------------------------------------------------
# Public — intentional distractor utilities (noise)
# ---------------------------------------------------------------------------

def get_sector_projected_commitments(sector: str) -> float:
    """Return the *projected* (irrelevant) aggregated commitments for a sector.
    This tool is **not** required to answer the main question but is made
    available to entice possible dead-ends for the agent.
    """
    value = _fetch_one(
        """
        SELECT SUM(projected_amount)
        FROM sector_commitments
        WHERE lower(sector) = lower(?);
        """,
        (sector,),
    )
    return 0.0 if value is None else float(value)


def list_available_sectors() -> List[str]:
    """List all distinct sector names present in the noise table."""
    rows = _fetch_all("SELECT DISTINCT sector FROM sector_commitments ORDER BY sector;")
    return [r[0] for r in rows]
