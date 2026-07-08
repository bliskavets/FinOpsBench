import sqlite3
from typing import List, Tuple, Union

"""
-------------------------------------------------------------------------------
tools_augmented.py
-------------------------------------------------------------------------------
High-level, human-readable helper functions that sit on top of the *augmented*
SQLite database produced by `synthetic_db_generator_augmented.py`.

Guiding principles for the toolkit:
  •  NO direct "free-form" SQL access is exposed to the agent.
  •  Each function is intentionally *narrow* so that an agent must chain
     several tool calls together (multi-hop reasoning) to reach the final
     answer.
  •  Several additional / distracting tools are provided.  They return true
     data but are *not* required to solve the benchmark question – their sole
     purpose is to increase the search space.
-------------------------------------------------------------------------------"""

_DB_PATH = "synthetic_finance.db"  # Default location (created by generator)

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: Tuple) -> Union[int, float, str]:
    """Run a SELECT that should yield exactly one row × one column."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return row[0]
    finally:
        conn.close()


def _fetch_multiple_rows(query: str, params: Tuple = tuple()) -> List[Tuple]:
    """Return *all* rows for the given SELECT statement (no post-processing)."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Dimension-lookup tools (one hop –> ID)
# ---------------------------------------------------------------------------

def get_year_id(year_label: str) -> int:
    """Return the internal surrogate ID that corresponds to the provided year."""
    query = "SELECT year_id FROM years WHERE label = ?;"
    return int(_fetch_single_value(query, (year_label,)))


def get_lease_type_id(lease_type_name: str) -> int:
    """Return the internal surrogate ID for the specified lease-type name."""
    query = "SELECT lease_type_id FROM lease_types WHERE name = ?;"
    return int(_fetch_single_value(query, (lease_type_name,)))

# ---------------------------------------------------------------------------
# Core analytical tools (required for the benchmark)
# ---------------------------------------------------------------------------

def get_scheduled_payment_millions(year_label: str, lease_type_name: str) -> float:
    """Return the *scheduled* lease payment (in millions) for a given
    (year, lease-type) combination.
    Example call:  get_scheduled_payment_millions("2016", "operating")
    """
    q = (
        "SELECT lp.amount_mn "
        "FROM lease_payments lp "
        "JOIN years y          ON y.year_id = lp.year_id "
        "JOIN lease_types lt   ON lt.lease_type_id = lp.lease_type_id "
        "WHERE y.label = ? AND lt.name = ?;"
    )
    return float(_fetch_single_value(q, (year_label, lease_type_name)))


def get_payment_summary_amount(lease_type_name: str, category: str) -> float:
    """Return the *summary* payment amount (in millions) for a lease type &
    category pair.  Only the row where category == "total_minimum_payments"
    is relevant to answer the question, but other categories exist.
    """
    q = (
        "SELECT ps.amount_mn "
        "FROM payment_summary ps "
        "JOIN lease_types lt ON lt.lease_type_id = ps.lease_type_id "
        "WHERE lt.name = ? AND ps.category = ?;"
    )
    return float(_fetch_single_value(q, (lease_type_name, category)))

# ---------------------------------------------------------------------------
# Supplementary / distracting tools (VALID but unnecessary for the answer)
# ---------------------------------------------------------------------------

def get_present_value_of_minimum_payments(lease_type_name: str) -> float:
    """Return the present value (PV) of minimum lease payments for the given
    lease type.  This metric is *not* required for the percentage calculation
    but might tempt an unwary agent down the wrong path.
    """
    return get_payment_summary_amount(lease_type_name, "present_value")


def get_interest_component_of_minimum_payments(lease_type_name: str) -> float:
    """Return the portion of the aggregate lease payments attributable to
    interest.  Pure distraction – not part of the core plan.
    """
    return get_payment_summary_amount(lease_type_name, "interest_component")


def list_asset_classes_for_lease_type(lease_type_name: str) -> List[str]:
    """List the asset classes (e.g., locomotives, freight cars) associated with
    a given lease type.  Totally irrelevant for the benchmark question.
    """
    q = (
        "SELECT DISTINCT la.class "
        "FROM lease_assets la "
        "JOIN lease_types lt ON lt.lease_type_id = la.lease_type_id "
        "WHERE lt.name = ?;"
    )
    rows = _fetch_multiple_rows(q, (lease_type_name,))
    return [r[0] for r in rows]  # Extract first col of each row

# ---------------------------------------------------------------------------
# Convenience aggregation helpers (optional / extra hop)
# ---------------------------------------------------------------------------

def get_total_scheduled_payment_for_year(year_label: str, lease_types: List[str]) -> float:
    """Aggregate the scheduled payments for the specified year across the set
    of lease_type names provided.  Although an agent *could* call this to get
    the 2016 combined figure, the function itself performs an additional hop,
    thereby increasing optional path variability.
    """
    total = 0.0
    for lt in lease_types:
        total += get_scheduled_payment_millions(year_label, lt)
    return total
