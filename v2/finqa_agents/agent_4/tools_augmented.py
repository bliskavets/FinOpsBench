import sqlite3
from pathlib import Path
from typing import List, Dict

"""
Collection of high-level, business-oriented helpers that an agent can use to
reason about the augmented financial database.  The helpers deliberately hide
SQL details so that tool-invocation is required to extract the information
necessary to compute the growth rate.

Multi-hop path (one *possible* correct chain)
============================================
1. Identify the exact legal name of the company that appears in the scenario
   description (``search_companies``).
2. Discover which metrics are tracked for that company (``list_metrics_for_company``)
   and pick the right code for *net revenue* («NET_REV»).
3. Verify that both 2007 and 2008 values exist for that metric
   (``list_available_years``).
4. Retrieve the numeric amounts for the two years of interest
   (``get_metric_value``) – two separate calls.
5. Compute the percentage change (``compute_percentage_change``).

Extra (decoy) helpers are provided so that the agent must choose the correct
sequence.
"""

###############################################################################
# Internals – NOT exposed to the agent                                         #
###############################################################################
MODULE_DIR = Path(__file__).parent
DB_PATH = MODULE_DIR / "synthetic_finance.db"

# Ensure the database exists (idempotent).  Import performed at runtime to
# avoid circular dependencies during type-checking.
try:
    import synthetic_db_generator_augmented as _gen  # type: ignore

    _gen.build_db(DB_PATH)
except Exception as _exc:  # pragma: no cover – defensive programming only
    raise RuntimeError("Unable to bootstrap the augmented DB") from _exc

def _query_db(query: str, params: tuple = ()):  # noqa: D401 (simple helper)
    """Run *query* and return all fetched rows."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row  # access columns by name
        cur = conn.execute(query, params)
        return cur.fetchall()


def _get_company_id(company_name: str) -> int:
    row = _query_db("SELECT company_id FROM company WHERE name = ?;", (company_name,))
    if not row:
        raise ValueError(f"Company '{company_name}' not found in database.")
    return int(row[0]["company_id"])


def _get_metric_id(metric_code: str) -> int:
    row = _query_db("SELECT metric_id FROM metric WHERE code = ?;", (metric_code,))
    if not row:
        raise ValueError(f"Metric code '{metric_code}' not recognised.")
    return int(row[0]["metric_id"])

###############################################################################
# Public tools – These are made available to the agent                         #
###############################################################################

def search_companies(keyword: str) -> List[str]:
    """Return a list of company names that *contain* the given keyword (case-insensitive)."""
    keyword_like = f"%{keyword.lower()}%"
    rows = _query_db(
        "SELECT name FROM company WHERE lower(name) LIKE ? ORDER BY name;",
        (keyword_like,),
    )
    return [r["name"] for r in rows]


def list_metrics_for_company(company_name: str) -> List[str]:
    """List all metric *codes* that have at least one entry for *company_name*."""
    cid = _get_company_id(company_name)
    rows = _query_db(
        """
        SELECT DISTINCT m.code
        FROM financials f
        JOIN metric m   USING(metric_id)
        WHERE f.company_id = ?
        ORDER BY m.code;""",
        (cid,),
    )
    return [r["code"] for r in rows]


def list_available_years(company_name: str, metric_code: str) -> List[int]:
    """Return chronological list of years for which *metric_code* exists for the company."""
    cid = _get_company_id(company_name)
    mid = _get_metric_id(metric_code)
    rows = _query_db(
        "SELECT year FROM financials WHERE company_id = ? AND metric_id = ? ORDER BY year;",
        (cid, mid),
    )
    return [int(r["year"]) for r in rows]


def get_metric_value(company_name: str, year: int, metric_code: str) -> float:
    """Return the *amount (in millions)* for the specified triple.

    Raises ``ValueError`` if the combination does not exist.
    """
    cid = _get_company_id(company_name)
    mid = _get_metric_id(metric_code)
    rows = _query_db(
        """
        SELECT amount_million
        FROM financials
        WHERE company_id = ? AND year = ? AND metric_id = ?;""",
        (cid, year, mid),
    )
    if not rows:
        raise ValueError(
            f"No record for {company_name} – {metric_code} – {year} found.")
    return float(rows[0]["amount_million"])


def compute_percentage_change(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Return percentage change from *old_value* → *new_value*, formatted as a string.

    Example: ``compute_percentage_change(100, 90)`` → ``"-10.0%"``
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute growth from a zero baseline.")
    pct = (new_value - old_value) / old_value * 100.0
    rounded = round(pct, decimals)
    if rounded == 0:
        rounded = abs(rounded)  # avoid "-0.0%"
    return f"{rounded:.{decimals}f}%"

###############################################################################
# Decoy helpers – present but *not* necessary for the solution                #
###############################################################################


def get_operating_income(company_name: str, year: int) -> float:
    """Return OPER_INC for the requested company/year (provided as a distraction)."""
    return get_metric_value(company_name, year, "OPER_INC")


def get_gross_revenue(company_name: str, year: int) -> float:
    """Return GROSS_REV for the requested company/year (decoy helper)."""
    return get_metric_value(company_name, year, "GROSS_REV")