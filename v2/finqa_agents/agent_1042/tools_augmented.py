import os
import sqlite3
from typing import List, Optional, Tuple

"""
Augmented toolset for interacting – at arm's-length – with the synthetic_finance.db
produced by *synthetic_db_generator_augmented.py*.

The raw database is purposely complex (multiple companies, networks, years) and is
NOT exposed directly.  Instead, a curated collection of helper functions is
exported here.  Each helper describes its intent in the docstring so that an LLM
agent can reason about which tool is useful for which sub-task.

IMPORTANT:  None of the tools returns the final percentage that the
question is asking for.  A multi-step plan is still required.
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

def _query_one(sql: str, params: Tuple) -> Optional[Tuple]:
    """Run *sql* with *params*; return first row or ``None``."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return row


def _query_all(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Run *sql* with *params*; return *all* rows as a list."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------

def list_all_companies() -> List[str]:
    """
    Return the names of every company present in the database.

    The full names are returned (e.g. "Union Pacific Corporation").  Agents can
    use this list to inspect available entities before selecting one to work
    with.
    """
    rows = _query_all("SELECT name FROM companies ORDER BY name ASC", ())
    return [r[0] for r in rows]


def get_company_id_by_name(company_name: str) -> int:
    """
    Given the *exact* company name (case sensitive), return its numeric
    ``company_id``.  Raises ``ValueError`` if the company does not exist.
    """
    row = _query_one("SELECT company_id FROM companies WHERE name = ?", (company_name,))
    if row is None:
        raise ValueError(f"Company '{company_name}' not found in the database")
    return int(row[0])


def get_primary_network_id(company_id: int) -> int:
    """
    Return the *primary* network identifier for a given company.

    A company might operate several named rail networks.  This helper returns
    the network that was first registered for that company in the database – a
    reasonable proxy for the organisation's main network.
    """
    row = _query_one(
        "SELECT network_id FROM rail_networks WHERE company_id = ? ORDER BY network_id ASC LIMIT 1",
        (company_id,),
    )
    if row is None:
        raise ValueError(f"Company id {company_id} has no networks registered")
    return int(row[0])


def get_total_route_miles(network_id: int, fiscal_year: int) -> int:
    """
    Fetch the **total** route-miles figure for the specified *network* and
    *fiscal_year*.

    The number includes mileage owned by the company **plus** mileage operated
    under trackage-rights or lease agreements.
    """
    row = _query_one(
        """
        SELECT total_route_miles
          FROM network_route_stats
         WHERE network_id = ? AND fiscal_year = ?
        """,
        (network_id, fiscal_year),
    )
    if row is None:
        raise ValueError(
            f"No total_route_miles found for network {network_id} in year {fiscal_year}"
        )
    return int(row[0])


def get_owned_route_miles(network_id: int, fiscal_year: int) -> int:
    """
    Fetch the **owned** route-miles figure for *network_id* in *fiscal_year*.
    """
    row = _query_one(
        """
        SELECT owned_route_miles
          FROM network_route_stats
         WHERE network_id = ? AND fiscal_year = ?
        """,
        (network_id, fiscal_year),
    )
    if row is None:
        raise ValueError(
            f"No owned_route_miles found for network {network_id} in year {fiscal_year}"
        )
    return int(row[0])

# ---------------------------------------------------------------------------
# Additional / potentially distracting helpers
# ---------------------------------------------------------------------------

def list_networks_for_company(company_id: int) -> List[int]:
    """Return *all* network identifiers that belong to *company_id*."""
    rows = _query_all(
        "SELECT network_id FROM rail_networks WHERE company_id = ? ORDER BY network_id ASC",
        (company_id,),
    )
    return [r[0] for r in rows]


def get_random_stats_snapshot(year: int) -> Tuple[str, int, int]:
    """
    Return **one random** (company_name, total, owned) triple for *year*.

    This tool is *not* necessary to solve the core task but may mislead overly
    greedy search strategies – it is included to raise the difficulty level.
    """
    row = _query_one(
        """
        SELECT c.name, nrs.total_route_miles, nrs.owned_route_miles
          FROM network_route_stats AS nrs
          JOIN rail_networks       AS rn ON rn.network_id   = nrs.network_id
          JOIN companies           AS c  ON c.company_id    = rn.company_id
         WHERE fiscal_year = ?
         ORDER BY RANDOM()
         LIMIT 1
        """,
        (year,),
    )
    # Returned as-is; the caller must interpret the meaning.
    if row is None:
        raise ValueError(f"No statistics found for year {year}")
    return row
