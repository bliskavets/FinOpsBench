import sqlite3
from datetime import datetime
from typing import List, Tuple, Optional

"""
Augmented toolset that interacts with the *augmented* synthetic_finance.db produced
by synthetic_db_generator_augmented.py.

The general design goal is to expose only high-level, well-described helpers instead
of allowing the agent to run arbitrary SQL.  The tools are intentionally organised
so that solving the target task requires chaining several of them (multi-hop
reasoning).
"""

_DB_PATH = "synthetic_finance.db"  # default location created by the generator

# ---------------------------------------------------------------------------
# Internal helpers – not exposed via __all__
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection (auto-closes via context manager)."""
    return sqlite3.connect(_DB_PATH)

# ---------------------------------------------------------------------------
# TOOL 1: natural-language date → ISO conversion
# ---------------------------------------------------------------------------

def convert_natural_date_to_iso(date_str: str) -> str:
    """Convert dates such as "may 31 2012" to the canonical ISO form "YYYY-MM-DD".

    The function is *case-insensitive* and tolerant to irregular spacing.
    """
    cleaned = " ".join(date_str.strip().split()).title()  # "May 31 2012"
    try:
        dt = datetime.strptime(cleaned, "%B %d %Y")
    except ValueError as exc:
        raise ValueError(f"Unsupported date format: {date_str}") from exc
    return dt.strftime("%Y-%m-%d")

# ---------------------------------------------------------------------------
# TOOL 2: map a company name to its internal database identifier
# ---------------------------------------------------------------------------

def find_company_id(company_name: str) -> Optional[int]:
    """Return the unique `id` of the given company as stored in the DB.

    Parameters
    ----------
    company_name : str
        Human-readable company name, e.g. "Global Payments".

    Returns
    -------
    int | None
        The company_id if found, otherwise *None*.
    """
    query = "SELECT id FROM companies WHERE LOWER(name) = LOWER(?) LIMIT 1;"
    with _get_connection() as conn:
        cur = conn.execute(query, (company_name,))
        row = cur.fetchone()
    return None if row is None else int(row[0])

# ---------------------------------------------------------------------------
# TOOL 3: obtain $100-normalised cumulative value for a company on a date
# ---------------------------------------------------------------------------

def get_normalised_value(company_id: int, iso_date: str) -> Optional[float]:
    """Retrieve the cumulative value (based on a $100 initial investment)
    for the specified company and reference date.

    NOTE:  The `iso_date` must be in YYYY-MM-DD format.  This tool intentionally
    requires the *company_id* instead of the plain text name to force the agent
    to call `find_company_id` beforehand (multi-hop reasoning).
    """
    query = (
        "SELECT cumulative_value FROM normalised_returns "
        "WHERE company_id = ? AND ref_date = ? LIMIT 1;"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (company_id, iso_date))
        row = cur.fetchone()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# TOOL 4: compute absolute profit given start & end cumulative values
# ---------------------------------------------------------------------------

def compute_total_profit(initial_investment: float, start_cum_value: float, end_cum_value: float) -> int:
    """Calculate the dollar profit (rounded to nearest $1) of an investment.

    Formula               : profit = initial_investment * (end / start − 1)
    Returned value type   : *int* (rounded)
    """
    if start_cum_value <= 0:
        raise ValueError("Start cumulative value must be positive.")
    profit = initial_investment * (end_cum_value / start_cum_value - 1)
    return int(round(profit))

# ---------------------------------------------------------------------------
# EXTRA / DISTRACTOR TOOLS – may appear useful but are *not* necessary
# ---------------------------------------------------------------------------

def list_sector_companies(sector_name: str) -> List[str]:
    """Return a list of company names that belong to the given sector."""
    query = "SELECT name FROM companies WHERE LOWER(sector) = LOWER(?);"
    with _get_connection() as conn:
        cur = conn.execute(query, (sector_name,))
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_close_price(company_name: str, iso_date: str) -> Optional[float]:
    """Fetch the *daily close price* of a company – this is *not* needed for
    the required calculation but may act as a tempting yet irrelevant path."""
    query = (
        "SELECT sp.close_price FROM stock_prices sp "
        "JOIN companies c ON c.id = sp.company_id "
        "WHERE LOWER(c.name) = LOWER(?) AND sp.price_date = ? LIMIT 1;"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (company_name, iso_date))
        row = cur.fetchone()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# What we expose to the agent
# ---------------------------------------------------------------------------

__all__ = [
    "convert_natural_date_to_iso",
    "find_company_id",
    "get_normalised_value",
    "compute_total_profit",
    # extras (potential distractions)
    "list_sector_companies",
    "get_close_price",
]
