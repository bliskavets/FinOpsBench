import os
import sqlite3
from typing import List, Dict, Union, Tuple

"""
Augmented Tools
---------------
These functions are a higher-level, *human-readable* API that gives controlled
access to the `synthetic_finance.db` database created by
`synthetic_db_generator_augmented.py`.

Goals when designing the toolset:
1. Make the path to the correct answer require **multiple hops** (e.g. discover
   which regions are relevant **then** fetch their acreage values).
2. Offer *distractor* information so that shallow policies may head in the
   wrong direction (e.g. blindly summing every region whose name contains
   "africa" will yield a wrong result because of deliberately injected noise).
3. Keep every tool easy to understand and self-contained – a real person or
   an LLM can combine them to form a reasoning chain.

The agent is **not** granted raw SQL access.  Everything it sees is via the
public functions declared below.
"""

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools – names start with an underscore)
# ---------------------------------------------------------------------------

DB_PATH = os.getenv("SYN_DB_PATH", "synthetic_finance.db")


def _ro_conn() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    # immutable=1 opens the DB read-only (safer) when URI mode is on
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)


def _canonical_region_name(name_or_alias: str) -> str:
    """Resolve *alias* → canonical region name; pass-through if already canonical.

    If the supplied value matches an entry in `region_aliases.alias`, the
    function returns the corresponding canonical `regions.name`.  Otherwise it
    simply returns the value trimmed of leading/trailing whitespace.
    """
    key = name_or_alias.strip()
    conn = _ro_conn()
    try:
        cur = conn.execute(
            """
            SELECT r.name
            FROM   region_aliases a
            JOIN   regions r ON r.id = a.region_id
            WHERE  LOWER(a.alias) = LOWER(?)
            """,
            (key,),
        )
        row = cur.fetchone()
        return row[0] if row else key
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public TOOLS (exported functions)
# ---------------------------------------------------------------------------

# 1) Discovery-focused helpers ------------------------------------------------

def list_all_regions() -> List[str]:
    """Return **all** canonical region names stored in the DB ordered A->Z."""
    conn = _ro_conn()
    try:
        cur = conn.execute("SELECT name FROM regions ORDER BY name;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_region_aliases() -> List[str]:
    """Return every alias defined in the DB (useful before resolving)."""
    conn = _ro_conn()
    try:
        cur = conn.execute("SELECT alias FROM region_aliases ORDER BY alias;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_regions_in_continent(continent: str, include_summaries: bool = True) -> List[str]:
    """Return every canonical region whose `continent` matches *continent*.

    Args:
        continent (str):  Name of the continent (case-insensitive).
        include_summaries (bool):  If *False* rows flagged as summaries
            (`is_summary = 1`) are filtered out.
    """
    conn = _ro_conn()
    try:
        sql = "SELECT name FROM regions WHERE LOWER(continent) = LOWER(?)"
        if not include_summaries:
            sql += " AND is_summary = 0"
        sql += " ORDER BY name;"
        cur = conn.execute(sql, (continent,))
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


# 2) Property / metadata helpers ---------------------------------------------

def is_summary_region(name_or_alias: str) -> bool:
    """Return *True* if the region (after alias resolution) is a summary row."""
    name = _canonical_region_name(name_or_alias)
    conn = _ro_conn()
    try:
        cur = conn.execute("SELECT is_summary FROM regions WHERE LOWER(name)=LOWER(?)", (name,))
        row = cur.fetchone()
        return bool(row[0]) if row else False
    finally:
        conn.close()


def get_continent_of_region(name_or_alias: str) -> Union[str, None]:
    """Return the continent string for the given region (alias aware)."""
    name = _canonical_region_name(name_or_alias)
    conn = _ro_conn()
    try:
        cur = conn.execute("SELECT continent FROM regions WHERE LOWER(name)=LOWER(?)", (name,))
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


# 3) Data-fetching helpers ----------------------------------------------------

def get_acres_thousands(name_or_alias: str, year: int) -> Union[int, None]:
    """Return the *net undeveloped acres* (in thousands) for the given region & year.

    The function transparently resolves aliases.
    """
    name = _canonical_region_name(name_or_alias)
    conn = _ro_conn()
    try:
        cur = conn.execute(
            """
            SELECT a.acres_k
            FROM   net_undeveloped_acreage a
            JOIN   regions r ON r.id = a.region_id
            WHERE  LOWER(r.name) = LOWER(?) AND a.year = ?
            """,
            (name, year),
        )
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def get_acres_for_regions(region_names: List[str], year: int) -> Dict[str, int]:
    """Bulk helper:  return a {region -> acres} mapping for *year*.

    Region names may be canonical names **or** aliases; resolution is applied
    per item right before querying the DB.
    """
    result: Dict[str, int] = {}
    for name in region_names:
        acres = get_acres_thousands(name, year)
        if acres is not None:
            # We deliberately keep the *original* key the caller used to avoid
            # information loss/give clues about alias handling.
            result[name] = acres
    return result


# 4) Convenience arithmetic helpers ------------------------------------------

def sum_acres(region_names: List[str], year: int) -> int:
    """Return the arithmetic sum of get_acres_thousands(r, year) for *region_names*."""
    total = 0
    for name in region_names:
        value = get_acres_thousands(name, year)
        if value is not None:
            total += value
    return total


# 5) Distractor / noise helpers ----------------------------------------------

def get_random_financial_ratio(region_name_or_alias: str) -> float:
    """A completely irrelevant ratio provided as noise (returns a deterministic constant)."""
    # Deterministic pseudo-random value derived from the string so tests are reproducible
    import hashlib, struct

    canonical = _canonical_region_name(region_name_or_alias)
    h = hashlib.sha256(canonical.encode("utf-8")).digest()
    # Use first 8 bytes as unsigned long long then scale to [0,1)
    val = struct.unpack(">Q", h[:8])[0]
    return (val % 10_000) / 10_000.0  # four-decimal places


# ---------------------------------------------------------------------------
# __all__ so that `from tools_augmented import *` only pulls public names -----
# ---------------------------------------------------------------------------

__all__: Tuple[str, ...] = (
    "list_all_regions",
    "list_region_aliases",
    "get_regions_in_continent",
    "is_summary_region",
    "get_continent_of_region",
    "get_acres_thousands",
    "get_acres_for_regions",
    "sum_acres",
    "get_random_financial_ratio",
)