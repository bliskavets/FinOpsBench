import os
import sqlite3
from typing import Dict, List, Tuple

"""
This module exposes higher-level, *safe* helper functions ("tools") that
an agent can invoke to reason over the augmented synthetic finance database.
Direct SQL access is prohibited – every exposure is deliberately scoped so
that an agent needs multiple hops to compose the final answer.
"""

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _open_conn() -> sqlite3.Connection:
    """Open a *read-only* SQLite connection to the synthetic finance DB."""
    uri = f"file:{os.path.abspath(DB_PATH)}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Publicly exposed TOOLS
# ---------------------------------------------------------------------------

# NOTE:   Each function below is intentionally limited in scope so that no
#         single call trivially reveals the final answer.  Agents must chain
#         several tools (≥2 hops) to solve the task.


def list_years_with_component_data() -> List[int]:
    """
    Return all calendar years for which at least *one* RSU fair-value component
    (service_only, internal_performance, market) is stored in the database.
    Example output: [2011, 2012, 2013, 2014, 2015, 2016]
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT DISTINCT year FROM rsu_vested_fair_value_components ORDER BY year"
        )
        rows = cur.fetchall()
    return [int(r[0]) for r in rows]


def list_component_types() -> List[str]:
    """
    Return the list of recognised RSU component types contained in the DB.
    (service_only, internal_performance, market, ...).
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT component_type FROM component_type_metadata")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_component_fair_value(year: int, component_type: str) -> float:
    """
    Given a calendar year *and* a component type, return the fair value (in
    millions) attributed to that component.  Raises ValueError if the pair is
    missing so that agents can fall back to alternate strategies.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fair_value FROM rsu_vested_fair_value_components
            WHERE year = ? AND component_type = ?
            """,
            (year, component_type),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No data for (year={year}, component_type='{component_type}').")
    return float(row[0])


def get_all_components_for_year(year: int) -> Dict[str, float]:
    """
    Convenience helper that returns a mapping {component_type: fair_value} for
    the requested year.  If the year does not exist, an empty dict is returned
    (rather than throwing), leaving room for logical checks by the agent.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT component_type, fair_value FROM rsu_vested_fair_value_components WHERE year = ?",
            (year,),
        )
        rows = cur.fetchall()
    return {ctype: float(val) for ctype, val in rows}


def get_total_fair_value_summary(year: int) -> float:
    """
    Try to fetch the *pre-computed* total fair value for a given year from the
    summary table.  NOTE: summaries are intentionally absent for some years –
    if the requested year is unavailable a ValueError is raised, encouraging
    the agent to aggregate component-level data via separate calls.
    """
    with _open_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_fair_value FROM rsu_vested_fair_values_summary WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Summary total for year {year} not found – aggregate components instead."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# Distraction / decoy tools (increase branching factor but remain truthful)
# ---------------------------------------------------------------------------

def get_random_decoy_metric(year: int) -> float:
    """
    Return an *irrelevant* synthetic metric for the given year, such as the
    fair-value of RSUs forfeited.  While accurate within the synthetic world,
    it does *not* help answer questions about *vested* RSUs but may entice
    superficial agents.
    """
    # This values are deterministic but serve no purpose for the target query.
    # Computed as (year * 1.234) mod 7 for reproducibility.
    return round(((year * 1.234) % 7), 2)
