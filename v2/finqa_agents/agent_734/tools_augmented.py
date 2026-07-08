import sqlite3
from typing import List, Dict, Tuple, Optional

"""tools_augmented.py

Tool suite operating on the *augmented* synthetic_finance.db database produced by
synthetic_db_generator_augmented.py.  These helper abstractions hide direct SQL
and expose semantic questions the agent might reasonably ask while solving the
Eurosport-subscriber task.

IMPORTANT:
    * Every function is a *tool* (public API) that can be linked to an agent.
    * No function provides unrestricted / raw SQL access.
    * A subset of the tools are sufficient to solve the real task (percentage
      of Eurosport 2 subscribers) while others add plausible-but-irrelevant
      capabilities to increase the search space for an LLM agent.
"""

DB_PATH = "synthetic_finance.db"  # default location expected by the harness

###############################################################################
# Internal helper
###############################################################################

def _ro_conn() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)

###############################################################################
# Core tools (required to reach the answer)
###############################################################################

def list_brands() -> List[str]:
    """Return every brand name present in the database (e.g. 'Eurosport')."""
    q = "SELECT name FROM brand ORDER BY name;"
    with _ro_conn() as conn:
        rows = conn.execute(q).fetchall()
    return [r[0] for r in rows]


def list_networks_by_brand(brand_name: str) -> List[str]:
    """Return all network names belonging to the specified brand.

    Example:
        >>> list_networks_by_brand('Eurosport')
        ['Eurosport', 'Eurosport 2', 'Eurosportnews']
    """
    q = (
        "SELECT n.name FROM network n JOIN brand b ON n.brand_id = b.id "
        "WHERE LOWER(b.name) = LOWER(?) ORDER BY n.name;"
    )
    with _ro_conn() as conn:
        rows = conn.execute(q, (brand_name,)).fetchall()
    return [r[0] for r in rows]


def get_subscribers_for_year(network_name: str, year: int) -> Optional[int]:
    """Return subscriber count (millions) for a given network and year.

    Args:
        network_name: Exact network name (case-insensitive).
        year: Calendar year of interest.

    Returns:
        Integer number of subscribers in millions or None if not found.
    """
    q = (
        "SELECT ss.subscribers_million FROM subscriber_stats ss "
        "JOIN network n ON ss.network_id = n.id "
        "WHERE LOWER(n.name) = LOWER(?) AND ss.year = ? LIMIT 1;"
    )
    with _ro_conn() as conn:
        row = conn.execute(q, (network_name, year)).fetchone()
    return row[0] if row else None


def get_total_subscribers_by_brand_for_year(brand_name: str, year: int) -> Optional[int]:
    """Aggregate subscribers across all networks of a brand for the provided year."""
    q = (
        "SELECT SUM(ss.subscribers_million) FROM subscriber_stats ss "
        "JOIN network n ON ss.network_id = n.id "
        "JOIN brand b ON n.brand_id = b.id "
        "WHERE LOWER(b.name) = LOWER(?) AND ss.year = ?;"
    )
    with _ro_conn() as conn:
        row = conn.execute(q, (brand_name, year)).fetchone()
    return row[0] if row and row[0] is not None else None

###############################################################################
# Supplementary / distraction tools (not needed for the final answer)
###############################################################################

def list_platforms() -> List[str]:
    """Return the names of every distribution platform stored in the DB."""
    q = "SELECT name FROM platform ORDER BY name;"
    with _ro_conn() as conn:
        rows = conn.execute(q).fetchall()
    return [r[0] for r in rows]


def get_network_platforms(network_name: str) -> List[str]:
    """Return distribution platforms on which the network is available."""
    q = (
        "SELECT p.name FROM platform p "
        "JOIN network_platform np ON p.id = np.platform_id "
        "JOIN network n ON np.network_id = n.id "
        "WHERE LOWER(n.name) = LOWER(?) ORDER BY p.name;"
    )
    with _ro_conn() as conn:
        rows = conn.execute(q, (network_name,)).fetchall()
    return [r[0] for r in rows]


def get_subscribers_series(network_name: str) -> List[Tuple[int, int]]:
    """Return (year, subscribers_million) for all years for a specific network."""
    q = (
        "SELECT year, subscribers_million FROM subscriber_stats ss "
        "JOIN network n ON ss.network_id = n.id "
        "WHERE LOWER(n.name) = LOWER(?) ORDER BY year;"
    )
    with _ro_conn() as conn:
        rows = conn.execute(q, (network_name,)).fetchall()
    return [(r[0], r[1]) for r in rows]

###############################################################################
# Public API list
###############################################################################

__all__ = [
    # core
    "list_brands",
    "list_networks_by_brand",
    "get_subscribers_for_year",
    "get_total_subscribers_by_brand_for_year",
    # supplementary / noise
    "list_platforms",
    "get_network_platforms",
    "get_subscribers_series",
]
