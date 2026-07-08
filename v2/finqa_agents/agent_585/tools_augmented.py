import sqlite3
from typing import List, Dict, Tuple, Optional

"""
A richer toolset built on top of the augmented synthetic finance database.
Each helper function shields agents from raw SQL while still requiring
multi-hop reasoning to arrive at the final answer.

DB schema created by synthetic_db_generator_augmented.py
-------------------------------------------------------
companies(id, name, ticker)
share_classes(id, company_id, class_name, security_type, is_active)
dividend_policies(id, share_class_id, policy_start_year, policy_end_year, annual_dividend_millions)
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools, but used by them)
# ---------------------------------------------------------------------------

def _connect():
    """Return a read-only SQLite connection to the synthetic database."""
    # URI mode allows us to open the DB read-only so accidental writes fail.
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetchall(query: str, params: Tuple = ()) -> List[sqlite3.Row]:
    """Run a SELECT and return all rows as sqlite3.Row objects."""
    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

# NOTE: Every public function includes a docstring because the docstring is
#       surfaced to the LLM agent as the natural-language description.


def list_companies() -> List[str]:
    """Return the list of all company names present in the database."""
    rows = _fetchall("SELECT name FROM companies ORDER BY name;")
    return [r["name"] for r in rows]


def get_company_ticker(company_name: str) -> str:
    """Return a company’s stock-market ticker symbol (e.g. "CE" for Celanese)."""
    rows = _fetchall(
        "SELECT ticker FROM companies WHERE LOWER(name) = LOWER(?);",
        (company_name,),
    )
    if not rows:
        raise ValueError(f"Company ‘{company_name}’ not found")
    return rows[0]["ticker"]


def list_share_classes(company_name: str, *, only_active: bool = False) -> List[str]:
    """Return every share-class name that belongs to the given company.

    If only_active=True, the list is restricted to share classes whose
    ‘is_active’ flag equals 1.
    """
    sql = (
        "SELECT sc.class_name FROM share_classes sc\n"
        "JOIN companies c  ON c.id = sc.company_id\n"
        "WHERE LOWER(c.name) = LOWER(?) "
    )
    params: List = [company_name]
    if only_active:
        sql += "AND sc.is_active = 1 "
    sql += "ORDER BY sc.class_name;"
    rows = _fetchall(sql, tuple(params))
    return [r["class_name"] for r in rows]


def get_dividend_policies_for_share_class(company_name: str, share_class: str) -> List[Dict]:
    """Return every dividend-policy record for a given (company, share class).

    Each dictionary in the returned list has the keys:
        • start_year
        • end_year
        • annual_dividend_millions
    The list is sorted by start_year ascending.
    """
    rows = _fetchall(
        """
        SELECT dp.policy_start_year AS start_year,
               dp.policy_end_year   AS end_year,
               dp.annual_dividend_millions AS annual
        FROM   dividend_policies dp
        JOIN   share_classes      sc ON sc.id = dp.share_class_id
        JOIN   companies          c  ON c.id  = sc.company_id
        WHERE  LOWER(c.name) = LOWER(?)
          AND  LOWER(sc.class_name) = LOWER(?)
        ORDER BY dp.policy_start_year;
        """,
        (company_name, share_class),
    )
    return [dict(start_year=r["start_year"], end_year=r["end_year"], annual_dividend_millions=r["annual"]) for r in rows]


def get_annual_dividend_for_year(company_name: str, share_class: str, year: int) -> float:
    """Return the *annual* cash dividend (in millions) that applies to a concrete calendar year.

    Internally this looks up the dividend_policies table and selects the policy
    whose [start_year, end_year] range includes the supplied year.
    Raises ValueError if no matching policy is found.
    """
    rows = _fetchall(
        """
        SELECT dp.annual_dividend_millions AS annual
        FROM   dividend_policies dp
        JOIN   share_classes      sc ON sc.id = dp.share_class_id
        JOIN   companies          c  ON c.id  = sc.company_id
        WHERE  LOWER(c.name) = LOWER(?)
          AND  LOWER(sc.class_name) = LOWER(?)
          AND  ? BETWEEN dp.policy_start_year AND dp.policy_end_year;
        """,
        (company_name, share_class, year),
    )
    if not rows:
        raise ValueError(
            f"No dividend policy found for {company_name} – {share_class} covering year {year}."
        )
    return float(rows[0]["annual"])


def calculate_quarterly_dividend(annual_dividend_millions: float) -> float:
    """Convert an *annual* dividend value (in millions) into the corresponding
    *per-quarter* value (in millions)."""
    return annual_dividend_millions / 4.0

# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (may steer naive agents)
# ---------------------------------------------------------------------------

def list_policies_time_range(company_name: str, share_class: str) -> List[Tuple[int, int]]:
    """Return just the (start_year, end_year) tuples for every dividend policy of a share class.
    Useful for timeline inspection but *does not* expose the dividend amounts.
    """
    policies = get_dividend_policies_for_share_class(company_name, share_class)
    return [(p["start_year"], p["end_year"]) for p in policies]


def average_annual_dividend(company_name: str, share_class: str) -> Optional[float]:
    """Return the average across *all* recorded dividend policies for a share class.
    This value is *not* needed for the current question but might look tempting.
    Returns None if the share class has no policy.
    """
    policies = get_dividend_policies_for_share_class(company_name, share_class)
    if not policies:
        return None
    return sum(p["annual_dividend_millions"] for p in policies) / len(policies)
